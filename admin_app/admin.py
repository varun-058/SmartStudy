from django.contrib import admin
from .models import User, Category, Subcategory, Tag, PlatformSettings, CertificateTemplate, AuditLog, ContentModerationReport


class SubcategoryInline(admin.TabularInline):
    model = Subcategory
    extra = 1
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'icon_name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [SubcategoryInline]


@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'slug', 'is_active', 'created_at')
    list_filter = ('is_active', 'category', 'created_at')
    search_fields = ('name', 'description', 'category__name')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    search_fields = ('name',)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ('username', 'email', 'role', 'is_active', 'is_staff', 'is_superuser', 'created_at')
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser', 'created_at')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-created_at',)


@admin.register(PlatformSettings)
class PlatformSettingsAdmin(admin.ModelAdmin):
    list_display = ('site_name', 'contact_email', 'maintenance_mode', 'allow_instructor_registration', 'updated_at')


@admin.register(CertificateTemplate)
class CertificateTemplateAdmin(admin.ModelAdmin):
    list_display = ('title', 'issuer_name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('title', 'issuer_name')


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('timestamp', 'actor', 'action', 'target_repr', 'ip_address')
    list_filter = ('action', 'timestamp')
    search_fields = ('actor__username', 'target_repr', 'details')
    readonly_fields = ('timestamp', 'actor', 'action', 'target_repr', 'details', 'ip_address')
    ordering = ('-timestamp',)


@admin.register(ContentModerationReport)
class ContentModerationReportAdmin(admin.ModelAdmin):
    list_display = ('id', 'reported_by', 'content_type_name', 'content_id', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('reported_by__username', 'reason', 'details')
    ordering = ('-created_at',)


