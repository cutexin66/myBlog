from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile
from .forms import UserRegisterForm, UserUpdateForm, ProfileUpdateForm, PasswordUpdateForm, UserDeleteForm


def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect('blog:post_list')
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'users/login.html')


def logout_view(request):
    logout(request)
    return redirect('blog:post_list')


def register(request):
    if request.method == 'POST':
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # 信号会自动创建用户资料
            username = form.cleaned_data.get('username')
            # 直接登录用户，无需再次认证
            login(request, user)
            messages.success(request, f'Account created for {username}! You are now logged in.')
            return redirect('blog:post_list')
    else:
        form = UserRegisterForm()
    return render(request, 'users/register.html', {'form': form})


@login_required
def profile(request):
    if request.method == 'POST':
        # 检查是否是密码更改请求
        if 'password_change' in request.POST:
            password_form = PasswordUpdateForm(request.user, request.POST)
            u_form = UserUpdateForm(instance=request.user)
            p_form = ProfileUpdateForm(instance=request.user.profile)
            
            if password_form.is_valid():
                password_form.save()
                messages.success(request, f'Your password has been updated!')
                return redirect('users:profile')
        else:
            # 处理个人资料更新
            u_form = UserUpdateForm(request.POST, instance=request.user)
            p_form = ProfileUpdateForm(request.POST, request.FILES, instance=request.user.profile)
            password_form = PasswordUpdateForm(request.user)
            
            if u_form.is_valid() and p_form.is_valid():
                u_form.save()
                p_form.save()
                messages.success(request, f'Your account has been updated!')
                return redirect('users:profile')
    else:
        u_form = UserUpdateForm(instance=request.user)
        p_form = ProfileUpdateForm(instance=request.user.profile)
        password_form = PasswordUpdateForm(request.user)
    
    context = {
        'u_form': u_form,
        'p_form': p_form,
        'password_form': password_form
    }
    return render(request, 'users/profile.html', context)


@login_required
def user_management(request):
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('blog:post_list')
    
    # 获取搜索查询
    search_query = request.GET.get('search', '')
    
    # 过滤用户
    users = User.objects.all()
    if search_query:
        users = users.filter(
            username__icontains=search_query) | \
            users.filter(email__icontains=search_query)
    
    # 按用户名排序
    users = users.order_by('username')
    
    if request.method == 'POST':
        user_id = request.POST.get('user_id')
        
        try:
            target_user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            messages.error(request, 'User not found.')
            return redirect('users:user_management')
        
        # 防止用户操作自己
        if target_user == request.user:
            messages.error(request, 'You cannot perform this action on your own account.')
            return redirect('users:user_management')
        
        # 防止非超级用户操作超级用户
        if target_user.is_superuser and not request.user.is_superuser:
            messages.error(request, 'You do not have permission to perform this action on a superuser.')
            return redirect('users:user_management')
        
        if 'delete_user' in request.POST:
            # 删除用户操作
            target_user.delete()
            messages.success(request, f'User {target_user.username} has been deleted.')
            return redirect('users:user_management')
        
        elif 'reset_password' in request.POST:
            # 重置密码操作
            target_user.set_password('password123')
            target_user.save()
            messages.success(request, f'Password for {target_user.username} has been reset to "password123".')
            return redirect('users:user_management')
        
        elif 'toggle_superuser' in request.POST:
            # 只有超级用户可以设置其他超级用户
            if not request.user.is_superuser:
                messages.error(request, 'You do not have permission to change superuser status.')
                return redirect('users:user_management')
            
            target_user.is_superuser = not target_user.is_superuser
            # 同时更新staff状态，保持一致
            target_user.is_staff = target_user.is_superuser
            target_user.save()
            
            status = "granted" if target_user.is_superuser else "revoked"
            messages.success(request, f'Superuser privileges {status} for {target_user.username}.')
            return redirect('users:user_management')
    
    context = {
        'users': users,
        'search_query': search_query,
    }
    return render(request, 'users/user_management.html', context)
