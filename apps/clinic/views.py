from django.shortcuts import render
from django.views.generic import TemplateView
from web_project import TemplateLayout
from django.db.models import Sum, F, Count, Q
from datetime import datetime, timedelta
from .models import Patient, Appointment, Service, Report
from django.views.generic import ListView
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.shortcuts import get_object_or_404
from django.utils import timezone
import json

"""
This file is a view controller for multiple pages as a module.
Here you can override the page view layout.
Refer to sample/urls.py file for more pages.
"""

class ClinicView(TemplateView):
    # Predefined function
    def get_context_data(self, **kwargs):
        # A function to init the global layout. It is defined in web_project/__init__.py file
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        context ["patients"] =  Patient.objects.all()
        context ["services"] =  Service.objects.all()
        
        return context
    
class website_dashboard(TemplateView):
    
    template_name = "index.html"
    
    def get_context_data(self, **kwargs):
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        
        # إحصائيات المرضى
        total_patients = Patient.objects.count()
        new_patients = Patient.objects.filter(created_at__gte=datetime.now()-timedelta(days=30)).count()
        
        # نسبة الجنس
        male_count = Patient.objects.filter(gender='male').count()
        female_count = Patient.objects.filter(gender='female').count()
        male_percentage = round((male_count / total_patients) * 100) if total_patients > 0 else 0
        female_percentage = round((female_count / total_patients) * 100) if total_patients > 0 else 0
        
        # إحصائيات المواعيد
        today = datetime.now()
        today_appointments = Appointment.objects.filter(created_at__date=today).count()
        completed_appointments = Appointment.objects.filter(status='completed').count()
        cancelled_appointments = Appointment.objects.filter(status='cancelled').count()
        pending_appointments = Appointment.objects.filter(status='pending').count()
        
        # إحصائيات الدخل
        daily_income = Appointment.objects.filter(
            created_at__date=today,
            status='completed'
        ).annotate(
            service_price=F('service__price')
        ).aggregate(total=Sum('service_price'))['total'] or 0

        weekly_income = Appointment.objects.filter(
            created_at__gte=datetime.now()-timedelta(days=7),
            status='completed'
        ).annotate(
            service_price=F('service__price')
        ).aggregate(total=Sum('service_price'))['total'] or 0

        monthly_income = Appointment.objects.filter(
            created_at__gte=datetime.now()-timedelta(days=30),
            status='completed'
        ).annotate(
            service_price=F('service__price')
        ).aggregate(total=Sum('service_price'))['total'] or 0
        
        # أكثر الخدمات طلباً
        popular_service = Service.objects.annotate(
            appointment_count=Count('appointment', filter=Q(appointment__created_at__gte=datetime.now()-timedelta(days=30)))
        ).order_by('-appointment_count').first()
        
        context.update({
            'total_patients': total_patients,
            'new_patients': new_patients,
            'male_percentage': male_percentage,
            'female_percentage': female_percentage,
            'today_appointments': today_appointments,
            'completed_appointments': completed_appointments,
            'cancelled_appointments': cancelled_appointments,
            'pending_appointments': pending_appointments,
            'daily_income': daily_income,
            'weekly_income': weekly_income,
            'monthly_income': monthly_income,
            'popular_service': {
                'name': popular_service.name if popular_service else 'لا يوجد',
                'count': popular_service.appointment_count if popular_service else 0
            }
        })
        
        context["layout_path"]
    
        return context
    

class PatientsListView(ListView):
    model = Patient
    template_name = "patients.html"
    context_object_name = "patients"
    paginate_by = 10  # الترقيم الصفحي
    ordering = ['id']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # فلترة حسب الجنس
        gender = self.request.GET.get('gender')
        if gender:
            queryset = queryset.filter(gender=gender)
        
        # بحث بالاسم أو الهاتف
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(phone__icontains=search_query)
            )
        
        return queryset.order_by('id')
    
    def get_context_data(self, **kwargs):
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        
        # إضافة معلومات الترقيم إلى السياق
        page_obj = context['page_obj']
        paginator = page_obj.paginator
        
        context.update({
            'current_gender': self.request.GET.get('gender', ''),
            'current_search': self.request.GET.get('search', ''),
            'paginator': paginator,
            'is_paginated': paginator.num_pages > 1,
        })
        return context
    
@csrf_exempt
def add_patient(request):
    if request.method == 'POST':
        patient_id = request.POST.get('patientId', None)
        name = request.POST.get('name')
        phone = request.POST.get('phone')
        age = request.POST.get('age')
        gender = request.POST.get('gender')
        address = request.POST.get('address', '')

        if patient_id:  # تعديل المريض
            patient = get_object_or_404(Patient, id=patient_id)
            patient.name = name
            patient.phone = phone
            patient.age = age
            patient.gender = gender
            patient.address = address
            patient.save()
            return JsonResponse({
                "success": True, 
                "id": patient.id, 
                "message": "تم تعديل بيانات المريض بنجاح!"
            })
        else:  # إضافة مريض جديد
            try:
                new_patient = Patient.objects.create(
                    name=name,
                    phone=phone,
                    age=age,
                    gender=gender,
                    address=address
                )
                return JsonResponse({
                    "success": True, 
                    "id": new_patient.id, 
                    "message": "تمت إضافة المريض بنجاح!"
                })
            except Exception as e:
                return JsonResponse({
                    "success": False, 
                    "errors": str(e)
                })
    
    return JsonResponse({
        "success": False, 
        "message": "طلب غير صالح"
    })

@csrf_exempt
def delete_patient(request, patient_id):
    if request.method == 'POST':
        patient = get_object_or_404(Patient, id=patient_id)
        patient.delete()
        return JsonResponse({
            "success": True, 
            "message": "تم حذف المريض بنجاح!"
        })
    
    return JsonResponse({
        "success": False, 
        "error": "طلب غير صالح"
    }, status=400)
    
    
class ServicesListView(ListView):
    model = Service
    template_name = "services.html"
    context_object_name = "services"
    
@csrf_exempt
def add_service(request):
    if request.method == 'POST':
        service_id = request.POST.get('serviceId', None)
        name = request.POST.get('name')
        duration = request.POST.get('duration')
        price = request.POST.get('price')
        description = request.POST.get('description', '')

        if service_id:  # تعديل الخدمة
            service = get_object_or_404(Service, id=service_id)
            service.name = name
            service.duration = duration
            service.price = price
            service.description = description
            service.save()
            return JsonResponse({
                "success": True, 
                "id": service.id, 
                "message": "تم تعديل الخدمة بنجاح!"
            })
        else:  # إضافة خدمة جديدة
            try:
                new_service = Service.objects.create(
                    name=name,
                    duration=duration,
                    price=price,
                    description=description
                )
                return JsonResponse({
                    "success": True, 
                    "id": new_service.id, 
                    "message": "تمت إضافة الخدمة بنجاح!"
                })
            except Exception as e:
                return JsonResponse({
                    "success": False, 
                    "errors": str(e)
                })
    
    return JsonResponse({
        "success": False, 
        "message": "طلب غير صالح"
    })

@csrf_exempt
def delete_service(request, service_id):
    if request.method == 'POST':
        service = get_object_or_404(Service, id=service_id)
        service.delete()
        return JsonResponse({
            "success": True, 
            "message": "تم حذف الخدمة بنجاح!"
        })
    
    return JsonResponse({
        "success": False, 
        "error": "طلب غير صالح"
    }, status=400)
    
class AppointmentsListView(ListView):
    model = Appointment
    template_name = "appointments.html"
    context_object_name = "appointments"
    paginate_by = 10
    
    def get_queryset(self):
        queryset = super().get_queryset().select_related('patient', 'service')
        
        # تطبيق الفلتر الافتراضي (قيد الانتظار) إذا لم يتم تحديد فلتر
        if 'status' not in self.request.GET:
            queryset = queryset.filter(status='pending')
        
        # فلترة حسب المريض
        patient_id = self.request.GET.get('patient')
        if patient_id:
            queryset = queryset.filter(patient_id=patient_id)
        
        # فلترة حسب الحالة
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # بحث بالاسم أو رقم الحجز
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(patient__name__icontains=search_query) |
                Q(service__name__icontains=search_query) |
                Q(appointment_number__icontains=search_query)
            )
        
        return queryset.order_by('-created_at', '-appointment_number')
    
    def get_context_data(self, **kwargs):
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        context.update({
            'patients': Patient.objects.all(),
            'services': Service.objects.all(),
            'current_patient': self.request.GET.get('patient', ''),
            'current_status': self.request.GET.get('status', 'pending'),  # قيمة افتراضية
            'current_search': self.request.GET.get('search', ''),
        })
        return context

class MedicalRecordListView(ListView):
    model = Appointment
    template_name = "medical_record.html"
    context_object_name = "appointments"
    ordering = ['-created_at']
    
    def get_queryset(self):
        patient_id = self.kwargs.get('patient_id')
        queryset = super().get_queryset().filter(patient_id=patient_id)\
                      .select_related('patient', 'service')
        
        # تطبيق الفلتر الافتراضي (قيد الانتظار) إذا لم يتم تحديد فلتر
        if 'status' not in self.request.GET:
            queryset = queryset.filter(status='completed')
            
        # فلترة حسب حالة الحجز
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # فلترة حسب الخدمة
        service_id = self.request.GET.get('service')
        if service_id:
            queryset = queryset.filter(service_id=service_id)
        
        # بحث في التقارير
        search_query = self.request.GET.get('search')
        if search_query:
            queryset = queryset.filter(
                Q(service__name__icontains=search_query) |
                Q(report__findings__icontains=search_query) |
                Q(report__treatment__icontains=search_query)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        patient_id = self.kwargs.get('patient_id')
        
        # الحصول على التقارير في استعلام منفصل لتحسين الأداء
        reports = Report.objects.filter(
            appointment__in=context['appointments']
        ).select_related('doctor')
        
        # إنشاء قاموس للتقارير للبحث السريع
        reports_dict = {report.appointment_id: report for report in reports}
        
        # جمع بيانات التقارير مع الحجوزات
        medical_history = []
        for appointment in context['appointments']:
            medical_history.append({
                'appointment': appointment,
                'report': reports_dict.get(appointment.id)
            })
        
       
        
        context.update({
            'patient': Patient.objects.get(id=patient_id),
            'medical_history': medical_history,
            'status_choices': Appointment.STATUS_CHOICES,
            'services': Service.objects.all(),
            'current_status': self.request.GET.get('status', 'completed'),
            'current_service': self.request.GET.get('service', ''),
            'current_search': self.request.GET.get('search', ''),
            
        })
        return context   
    
@csrf_exempt
def add_appointment(request):
    if request.method == 'POST':
        appointment_id = request.POST.get('appointmentId', None)
        patient_id = request.POST.get('patient_id')
        service_id = request.POST.get('service_id')
        paid_amount = request.POST.get('paid_amount')

        try:
            service = Service.objects.get(id=service_id)
            total_cost = service.price

            # عملية التعديل
            if appointment_id:
                appointment = get_object_or_404(Appointment, id=appointment_id)
                # لا تسمح بتغيير المريض عند التعديل من صفحة المرضى
                if not request.GET.get('from_patient_page'):
                    appointment.patient_id = patient_id
                appointment.service_id = service_id
                appointment.paid_amount = paid_amount
                appointment.save()
                return JsonResponse({
                    "success": True, 
                    "message": "تم تعديل الموعد بنجاح!"
                })
            
            # عملية الإضافة
            else:
                new_appointment = Appointment(
                    patient_id=patient_id,
                    service_id=service_id,
                    paid_amount=paid_amount,
                    status='pending'  # الحالة الافتراضية
                )
                new_appointment.save()
                return JsonResponse({
                    "success": True, 
                    "id": new_appointment.id, 
                    "message": "تم حجز الموعد بنجاح!"
                })
        except Service.DoesNotExist:
            return JsonResponse({
                "success": False, 
                "errors": "الخدمة المحددة غير موجودة"
            })
        except Exception as e:
            return JsonResponse({
                "success": False, 
                "errors": str(e)
            })
    else:
        return JsonResponse({"success": False, "message": "طلب غير صالح"})
    
    
@csrf_exempt
def add_appointment_from_patient(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            patient_id = data.get('patient_id')
            service_id = data.get('service_id')
            paid_amount = data.get('paid_amount')
            
            # التحقق من البيانات المطلوبة
            if not all([patient_id, service_id, paid_amount]):
                return JsonResponse({
                    "success": False,
                    "message": "جميع الحقول مطلوبة"
                }, status=400)
                
            service = Service.objects.get(id=service_id)
            patient = Patient.objects.get(id=patient_id)
            
            new_appointment = Appointment(
                patient=patient,
                service=service,
                paid_amount=paid_amount,
                status='pending'
            )
            new_appointment.save()
            
            return JsonResponse({
                "success": True,
                "message": "تم حجز الموعد بنجاح",
                "appointment_id": new_appointment.id
            })
            
        except Service.DoesNotExist:
            return JsonResponse({
                "success": False,
                "message": "الخدمة المحددة غير موجودة"
            }, status=404)
        except Patient.DoesNotExist:
            return JsonResponse({
                "success": False,
                "message": "المريض غير موجود"
            }, status=404)
        except Exception as e:
            return JsonResponse({
                "success": False,
                "message": str(e)
            }, status=500)
    
    return JsonResponse({
        "success": False,
        "message": "طريقة الطلب غير مسموحة"
    }, status=405)
    
    
@csrf_exempt
def cancel_appointment(request, appointment_id):
    if request.method == 'POST':
        try:
            appointment = Appointment.objects.get(id=appointment_id)
            appointment.status = 'cancelled'
            appointment.save()
            return JsonResponse({"success": True, "message": "تم إلغاء الموعد بنجاح!"})
        except Appointment.DoesNotExist:
            return JsonResponse({"success": False, "error": "لم يتم العثور على الموعد"}, status=404)
    return JsonResponse({"success": False, "error": "طلب غير صالح"}, status=400)

@csrf_exempt
def complete_appointment(request, appointment_id):
    if request.method == 'POST':
        try:
            appointment = Appointment.objects.get(id=appointment_id)
            appointment.status = 'completed'
            appointment.save()
            return JsonResponse({"success": True, "message": "تم تغيير حالة الموعد إلى مكتمل!"})
        except Appointment.DoesNotExist:
            return JsonResponse({"success": False, "error": "لم يتم العثور على الموعد"}, status=404)
    return JsonResponse({"success": False, "error": "طلب غير صالح"}, status=400)

def appointment_details(request, appointment_id):
    try:
        appointment = Appointment.objects.select_related('patient', 'service').get(id=appointment_id)
        reports = Report.objects.filter(appointment=appointment).select_related('doctor')
        
        status_display = dict(Appointment.STATUS_CHOICES).get(appointment.status, appointment.status)
        status_class = {
            'pending': 'bg-label-warning',
            'completed': 'bg-label-success',
            'cancelled': 'bg-label-danger'
        }.get(appointment.status, 'bg-label-secondary')
        
        return JsonResponse({
            "success": True,
            "appointment": {
                "appointment_number": appointment.appointment_number,
                "patient_name": appointment.patient.name,
                "service_name": appointment.service.name if appointment.service else "N/A",
                "service_price": float(appointment.service.price) if appointment.service else 0,
                "date": appointment.created_at.strftime('%Y-%m-%d'),
                "status": status_display,
                "status_class": status_class,
                "total_cost": float(appointment.total_cost),
                "paid_amount": float(appointment.paid_amount),
                "remaining_amount": float(appointment.remaining_amount),
            },
            "reports": [
                {
                    "findings": report.findings,
                    "treatment": report.treatment,
                    "created_at": report.created_at.strftime('%Y-%m-%d %H:%M'),
                    "doctor": report.doctor.get_full_name() or report.doctor.username
                }
                for report in reports
            ]
        })
    except Appointment.DoesNotExist:
        return JsonResponse({"success": False, "error": "لم يتم العثور على الموعد"}, status=404)
    

@csrf_exempt
def add_report(request):
    if request.method == 'POST':
        try:
            # استقبال البيانات سواء من FormData أو JSON
            if request.content_type == 'application/json':
                data = json.loads(request.body)
                appointment_id = data.get('appointment_id')
                findings = data.get('findings', '')
                treatment = data.get('treatment', '')
            else:
                appointment_id = request.POST.get('appointment_id')
                findings = request.POST.get('findings', '')
                treatment = request.POST.get('treatment', '')

            if not appointment_id:
                return JsonResponse({
                    "success": False,
                    "error": "معرف الموعد مطلوب"
                }, status=400)

            # التحقق من وجود الموعد
            appointment = Appointment.objects.get(id=appointment_id)
            
            # التحقق من عدم وجود تقرير مسبق
            if hasattr(appointment, 'report'):
                return JsonResponse({
                    "success": False,
                    "error": "هذا الموعد لديه تقرير مسبقاً"
                }, status=400)

            # إنشاء التقرير
            report = Report(
                appointment=appointment,
                doctor=request.user,
                findings=findings,
                treatment=treatment
            )
            report.save()
            
            # تحديث حالة الموعد
            appointment.status = 'completed'
            appointment.save()
            
            return JsonResponse({
                "success": True,
                "message": "تم إضافة التقرير بنجاح!",
                "report_id": report.id
            })
            
        except Appointment.DoesNotExist:
            return JsonResponse({
                "success": False,
                "error": "لم يتم العثور على الموعد"
            }, status=404)
            
        except Exception as e:
            return JsonResponse({
                "success": False,
                "error": str(e)
            }, status=500)
            
    return JsonResponse({
        "success": False,
        "error": "طريقة الطلب غير مسموحة"
    }, status=405)

class FinancialReportsView(TemplateView):
    template_name = "financial_reports.html"
    
    def get_context_data(self, **kwargs):
        context = TemplateLayout.init(self, super().get_context_data(**kwargs))
        
        # الحصول على معاملات الفلترة من الرابط
        report_type = self.request.GET.get('report_type', 'day')
        custom_date = self.request.GET.get('custom_date')
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        
        # فلترة البيانات حسب الفترة المحددة
        appointments = Appointment.objects.filter(status='completed')
        
        if report_type == 'day' and custom_date:
            appointments = appointments.filter(created_at__date=custom_date)
        elif report_type == 'week' and custom_date:
            week_date = timezone.datetime.strptime(custom_date, '%Y-%m-%d').date()
            start_week = week_date - timedelta(days=week_date.weekday())
            end_week = start_week + timedelta(days=6)
            appointments = appointments.filter(created_at__date__range=[start_week, end_week])
        elif report_type == 'month' and custom_date:
            year, month = custom_date.split('-')[0], custom_date.split('-')[1]
            appointments = appointments.filter(created_at__year=year, created_at__month=month)
        elif report_type == 'year' and custom_date:
            appointments = appointments.filter(created_at__year=custom_date)
        elif report_type == 'custom' and start_date and end_date:
            appointments = appointments.filter(created_at__date__range=[start_date, end_date])
        else:
            # افتراضيًا عرض بيانات اليوم
            today = timezone.now().date()
            appointments = appointments.filter(created_at__date=today)
        
        # حساب الإحصائيات
        total_appointments = appointments.count()
        total_income = appointments.aggregate(Sum('paid_amount'))['paid_amount__sum'] or 0
        total_remaining = sum(app.remaining_amount for app in appointments if app.service)
        
        context.update({
            'appointments': appointments,
            'total_appointments': total_appointments,
            'total_income': total_income,
            'total_remaining': total_remaining,
            'report_type': report_type,
            'custom_date': custom_date,
            'start_date': start_date,
            'end_date': end_date,
            'services': Service.objects.all(),
        })
        return context


    