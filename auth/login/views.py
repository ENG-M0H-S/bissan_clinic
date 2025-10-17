from django.shortcuts import redirect
from django.contrib.auth import authenticate, login
from django.contrib.auth.models import User
from django.contrib import messages
from auth.utils import LimitLoginAttempt
from auth.views import AuthView


class LoginView(AuthView):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect("index")
        return super().get(request)

    def post(self, request):
        if request.method == "POST":
            username = request.POST.get("username")
            password = request.POST.get("password")
            
            # التحقق من إدخال البيانات
            if not (username and password):
                messages.error(request, "الرجاء إدخال اسم المستخدم وكلمة المرور.")
                return redirect("login")
            
            limit_login = LimitLoginAttempt()
            block_message = limit_login(username)
            
            if block_message:
                messages.error(request, block_message)
                return redirect("login")
            
            # التحقق من وجود المستخدم
            user = User.objects.filter(username=username).first()
            if user is None:
                messages.error(request, "اسم المستخدم غير مسجل.")
                return redirect("login")
            
            # التحقق من صحة كلمة المرور
            authenticated_user = authenticate(request, username=username, password=password)
            
            if authenticated_user is not None:
                # مسح محاولات الدخول الفاشلة إذا نجح الدخول
                limit_login.clear(username)
                
                # تسجيل دخول المستخدم
                login(request, authenticated_user)
                
                # التوجيه بعد تسجيل الدخول
                if "next" in request.POST:
                    return redirect(request.POST["next"])
                return redirect("index")
            else:
                # زيادة عدد المحاولات الفاشلة
                error_message = limit_login.attempt(username)
                messages.error(request, error_message)
                return redirect("login")