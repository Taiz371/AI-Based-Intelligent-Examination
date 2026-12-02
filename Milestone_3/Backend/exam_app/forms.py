from django import forms
from .models import Student, Teacher

class StudentRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'At least 8 characters'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter password'}))

    class Meta:
        model = Student
        fields = ['first_name', 'last_name', 'email', 'institute', 'roll_number', 'class_year', 'password']
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Last name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@school.edu'}),
            'institute': forms.TextInput(attrs={'placeholder': 'School / college'}),
            'roll_number': forms.TextInput(attrs={'placeholder': 'e.g. 23EEE101'}),
            'class_year': forms.TextInput(attrs={'placeholder': 'e.g. B.E. Year 4'}),
        }

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if self._meta.model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        pw = self.cleaned_data.get('password') or ''
        if len(pw) < 8:
            raise forms.ValidationError('Password must be at least 8 characters.')
        return pw

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match!")
        return cleaned_data


class TeacherRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'At least 8 characters'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter password'}))

    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'email', 'institute', 'department', 'password']
        widgets = {
            'first_name': forms.TextInput(attrs={'placeholder': 'First name'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Last name'}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@school.edu'}),
            'institute': forms.TextInput(attrs={'placeholder': 'School / college'}),
            'department': forms.TextInput(attrs={'placeholder': 'e.g. Computer Science'}),
        }

    def clean_email(self):
        email = (self.cleaned_data.get('email') or '').strip().lower()
        if self._meta.model.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_password(self):
        pw = self.cleaned_data.get('password') or ''
        if len(pw) < 8:
            raise forms.ValidationError('Password must be at least 8 characters.')
        return pw

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password and password != confirm_password:
            self.add_error('confirm_password', "Passwords do not match!")
        return cleaned_data


class TeacherProfileForm(forms.ModelForm):
    """Teacher edits their own profile. Email, status and password are NOT editable here."""
    class Meta:
        model = Teacher
        fields = ['first_name', 'last_name', 'institute', 'department', 'designation', 'phone', 'bio']
        widgets = {'bio': forms.Textarea(attrs={'rows': 4, 'maxlength': 600})}

    def clean_phone(self):
        phone = (self.cleaned_data.get('phone') or '').strip()
        digits = ''.join(c for c in phone if c.isdigit())
        if phone and not (7 <= len(digits) <= 15):
            raise forms.ValidationError('Enter a valid phone number (7-15 digits).')
        return phone

    def clean(self):
        data = super().clean()
        for f in ('first_name', 'last_name', 'institute', 'department'):
            if f in data:
                data[f] = ' '.join((data[f] or '').split())
                if not data[f]:
                    self.add_error(f, 'This field cannot be blank.')
        return data


class ChangePasswordForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput)
    new_password = forms.CharField(widget=forms.PasswordInput, min_length=8)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def __init__(self, *a, teacher=None, **k):
        super().__init__(*a, **k)
        self.teacher = teacher

    def clean(self):
        from django.contrib.auth.hashers import check_password
        data = super().clean()
        cur, new, conf = data.get('current_password'), data.get('new_password'), data.get('confirm_password')
        if cur and self.teacher and not check_password(cur, self.teacher.password):
            self.add_error('current_password', 'Current password is incorrect.')
        if new and conf and new != conf:
            self.add_error('confirm_password', 'Passwords do not match.')
        if new and cur and new == cur:
            self.add_error('new_password', 'Choose a password different from your current one.')
        return data


class UserLoginForm(forms.Form):
    def clean_email(self):
        return (self.cleaned_data.get('email') or '').strip().lower()

    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'placeholder': 'you@school.edu',
            'class': 'w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-orange-500'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter your password',
            'class': 'w-full px-4 py-2.5 border border-slate-200 rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-orange-500'
        })
    )