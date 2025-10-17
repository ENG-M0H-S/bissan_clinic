from django.urls import path
from .views import *
from django.contrib.auth.decorators import login_required


urlpatterns = [
    path(
        "",
        login_required(website_dashboard.as_view(template_name="index.html")),
        name="index",
    ),
   
    path(
        "patients/",
        login_required(ClinicView.as_view(template_name="patients.html")),
        name="patients",
    ),
    path(
        "services/",
        login_required(ClinicView.as_view(template_name="services.html")),
        name="services",
    ),
    path(
        "appointments/",
        login_required(AppointmentsListView.as_view(template_name="appointments.html")),
        name="appointments",
    ),
    
    
    path('patients_list/', PatientsListView.as_view(), name='patients_list'),
    path('patients/add/', add_patient, name='add_patient'),
    path('patients/edit/', add_patient, name='edit_patient'),  # نفس الدالة ولكن مع ID
    path('patients/delete/<int:patient_id>/', delete_patient, name='delete_patient'),
    
    path('services/', ServicesListView.as_view(), name='services_list'),
    path('services/add/', add_service, name='add_service'),
    path('services/edit/', add_service, name='edit_service'),  # نفس الدالة ولكن مع ID
    path('services/delete/<int:service_id>/', delete_service, name='delete_service'),
    
    path('appointments/add/', add_appointment, name='add_appointment'),
    path('appointments/add/from_patient/', add_appointment_from_patient, name='add_appointment_from_patient'),
    path('appointments/edit/', add_appointment, name='edit_appointment'),
    path('appointments/cancel/<int:appointment_id>/', cancel_appointment, name='cancel_appointment'),
    path('appointments/complete/<int:appointment_id>/', complete_appointment, name='complete_appointment'),
    path('appointments/details/<int:appointment_id>/', appointment_details, name='appointment_details'),
    path('appointments/add-report/', add_report, name='add_report'),
    
    path('patients/<int:patient_id>/medical-record/',MedicalRecordListView.as_view(),name='patient_medical_record'),
    
    
    path(
        "reports/financial/",
        login_required(FinancialReportsView.as_view(template_name="financial_reports.html")),
        name="Financial_Reports",
    ),
]
