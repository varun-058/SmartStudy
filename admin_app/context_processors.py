from .models import PlatformSettings, Category

def platform_context(request):
    try:
        settings = PlatformSettings.get_settings()
        categories = Category.objects.filter(is_active=True)[:10]
    except Exception:
        settings = None
        categories = []

    user_customizations = {}
    if hasattr(request, 'user') and request.user.is_authenticated:
        try:
            from learner_app.services.perk_service import PerkService
            user_customizations = PerkService.get_learner_active_customizations(request.user)
        except Exception:
            user_customizations = {}

    return {
        'platform_settings': settings,
        'global_categories': categories,
        'active_perks': user_customizations,
    }
