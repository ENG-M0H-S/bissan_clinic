from django.db import models
from django.contrib.auth.models import User

class Patient(models.Model):
    name = models.CharField(max_length=100, verbose_name="اسم المريض")
    phone = models.CharField(max_length=20, verbose_name="رقم الهاتف")
    age = models.IntegerField(verbose_name="العمر")
    address = models.TextField(blank=True, verbose_name="العنوان")
    gender = models.CharField(max_length=10, choices=[('male', 'ذكر'), ('female', 'أنثى')], verbose_name="الجنس")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")

    def __str__(self):
        return self.name

class Service(models.Model):
    name = models.CharField(max_length=100, verbose_name="اسم الخدمة")
    duration = models.IntegerField(help_text="المدة بالدقائق", verbose_name="مدة الخدمة")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="سعر الخدمة")
    description = models.TextField(blank=True, verbose_name="وصف الخدمة")

    def __str__(self):
        return self.name

class Appointment(models.Model):
    patient = models.ForeignKey(Patient, on_delete=models.CASCADE, verbose_name="المريض")
    service = models.ForeignKey(Service, on_delete=models.SET_NULL, null=True, verbose_name="الخدمة")
    appointment_number = models.IntegerField(verbose_name="رقم الحجز", unique=True, editable=False, blank=True, null=True)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="المبلغ المدفوع")
    
    STATUS_CHOICES = [
        ('pending', 'قيد الانتظار'),
        ('completed', 'مكتمل'),
        ('cancelled', 'ملغى'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', verbose_name="حالة الموعد")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")


    def save(self, *args, **kwargs):
        if not self.appointment_number:
            # توليد رقم حجز تلقائي
            last_appointment = Appointment.objects.order_by('-appointment_number').first()
            self.appointment_number = (last_appointment.appointment_number + 1) if last_appointment else 1
        
        super().save(*args, **kwargs)
    @property
    def remaining_amount(self):
        if self.service:
            return self.service.price - self.paid_amount
        return 0
    
    @property
    def total_cost(self):
        if self.service:
            return self.service.price
        return 0
    def __str__(self):
        return f"حجز #{self.appointment_number} - {self.patient.name}"   
    
class Report(models.Model):
    appointment = models.OneToOneField(Appointment, on_delete=models.CASCADE, verbose_name="الموعد")
    doctor = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="الطبيب")
    findings = models.TextField(verbose_name="النتائج")
    treatment = models.TextField(verbose_name="العلاج")
    notes = models.TextField(blank=True, verbose_name="ملاحظات")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الإنشاء")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="تاريخ التحديث")

    def __str__(self):
        return f"تقرير {self.appointment.patient.name}"

class Payment(models.Model):
    appointment = models.ForeignKey(Appointment, on_delete=models.CASCADE, verbose_name="الموعد")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="المبلغ")
    payment_method = models.CharField(max_length=50, choices=[
        ('cash', 'نقدي'),
        ('card', 'بطاقة ائتمان'),
        ('insurance', 'تأمين'),
    ], default='cash', verbose_name="طريقة الدفع")
    notes = models.TextField(blank=True, verbose_name="ملاحظات")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="تاريخ الدفع")

    def __str__(self):
        return f"دفعة {self.amount} لموعد {self.appointment.id}"
