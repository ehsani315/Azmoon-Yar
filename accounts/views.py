import re
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.shortcuts import render, redirect


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next') or 'dashboard:index'
            return redirect(next_url)
        messages.error(request, 'نام کاربری یا رمز عبور اشتباه است.')
    return render(request, 'accounts/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:index')
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        full_name = request.POST.get('full_name', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        if not username or not password:
            messages.error(request, 'لطفاً نام کاربری و رمز عبور را وارد کنید.')
        elif not re.fullmatch(r'[A-Za-z0-9]{3,30}', username):
            messages.error(request, 'نام کاربری باید ۳ تا ۳۰ کاراکتر و فقط شامل حروف انگلیسی و اعداد (بدون فاصله) باشد.')
        elif password != password2:
            messages.error(request, 'رمز عبور و تکرار آن مطابقت ندارند.')
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, 'این نام کاربری قبلاً ثبت شده است.')
        else:
            user = User.objects.create_user(username=username, password=password)
            user.profile.full_name = full_name
            user.profile.save()
            login(request, user)
            return redirect('dashboard:index')
    return render(request, 'accounts/register.html')


def logout_view(request):
    logout(request)
    return redirect('accounts:login')
