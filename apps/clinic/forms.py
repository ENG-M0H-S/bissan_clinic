from django import forms
from .models import Appointment, Report, FinancialRecord, Patient

class PatientForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = '__all__'

class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['patient', 'date', 'reason']

class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['findings', 'treatment']

class FinancialRecordForm(forms.ModelForm):
    class Meta:
        model = FinancialRecord
        fields = ['amount', 'notes']