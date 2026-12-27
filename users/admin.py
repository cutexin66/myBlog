from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from .models import Profile


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'bio', 'birth_date')
    list_filter = ('birth_date',)
    search_fields = ('user__username', 'bio')
    date_hierarchy = 'birth_date'
    ordering = ('user',)
    list_per_page = 20


# Add Profile inline to User admin
class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_plural = 'profiles'


# Customize User admin
class CustomUserAdmin(UserAdmin):
    inlines = (ProfileInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'is_staff', 'date_joined')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'date_joined')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    date_hierarchy = 'date_joined'
    ordering = ('username',)


# Unregister the default User admin and register the custom one
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
