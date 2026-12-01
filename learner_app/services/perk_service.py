from django.db import transaction
from django.utils import timezone
from ..models import (
    Perk, LearnerPerk, LearnerProfile, CoinTransaction
)


DEFAULT_PERKS = [
    # -------------------------------------------------------------
    # A. Profile Customization Perks
    # -------------------------------------------------------------
    {
        'code': 'FRAME_GOLDEN_SCHOLAR',
        'name': 'Golden Scholar Frame',
        'description': 'A radiant gold metallic trim framing your avatar across profile and community pages.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.AVATAR_FRAME,
        'coin_price': 50,
        'icon_class': 'fa-crown',
        'preview_css': 'frame-gold',
        'accent_color': '#f59e0b',
        'order': 1,
    },
    {
        'code': 'FRAME_CYBER_NEON',
        'name': 'Cyber Neon Frame',
        'description': 'A glowing cybernetic cyan gradient ring framing your avatar.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.AVATAR_FRAME,
        'coin_price': 75,
        'icon_class': 'fa-circle-notch',
        'preview_css': 'frame-cyan',
        'accent_color': '#06b6d4',
        'order': 2,
    },
    {
        'code': 'FRAME_EMERALD_MASTERY',
        'name': 'Emerald Mastery Frame',
        'description': 'An elegant deep emerald jewel trim denoting serious academic perseverance.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.AVATAR_FRAME,
        'coin_price': 100,
        'icon_class': 'fa-gem',
        'preview_css': 'frame-emerald',
        'accent_color': '#10b981',
        'order': 3,
    },
    {
        'code': 'BG_COSMIC_NEBULA',
        'name': 'Cosmic Nebula Header',
        'description': 'Transforms your learning portfolio header with a deep celestial nebula mesh.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.PROFILE_BG,
        'coin_price': 80,
        'icon_class': 'fa-galactic-republic',
        'preview_css': 'bg-nebula',
        'accent_color': '#6366f1',
        'order': 4,
    },
    {
        'code': 'BG_SUNSET_HORIZON',
        'name': 'Sunset Horizon Header',
        'description': 'A warm sunset violet-to-amber mesh style for your public portfolio banner.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.PROFILE_BG,
        'coin_price': 80,
        'icon_class': 'fa-sun',
        'preview_css': 'bg-sunset',
        'accent_color': '#f97316',
        'order': 5,
    },
    {
        'code': 'BADGE_SCHOLAR_ELITE',
        'name': 'Curious Mind Special Badge',
        'description': 'An exclusive special profile badge showcasing a verified curious learner flair.',
        'category': Perk.Category.PROFILE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.PROFILE_BADGE,
        'coin_price': 40,
        'icon_class': 'fa-sparkles',
        'preview_css': 'badge-curious',
        'accent_color': '#8b5cf6',
        'order': 6,
    },

    # -------------------------------------------------------------
    # B. Interface Themes
    # -------------------------------------------------------------
    {
        'code': 'THEME_CYBERPUNK_CYAN',
        'name': 'Ocean Cyan Accent Theme',
        'description': 'Switches your primary interactive elements, active tabs, and primary buttons to vivid oceanic cyan.',
        'category': Perk.Category.THEME,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.ACCENT_THEME,
        'coin_price': 120,
        'icon_class': 'fa-water',
        'preview_css': 'theme-cyan',
        'accent_color': '#0ea5e9',
        'order': 10,
    },
    {
        'code': 'THEME_EMERALD_FOREST',
        'name': 'Emerald Forest Accent Theme',
        'description': 'Calming woodland emerald accents across navigation, links, and buttons.',
        'category': Perk.Category.THEME,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.ACCENT_THEME,
        'coin_price': 120,
        'icon_class': 'fa-leaf',
        'preview_css': 'theme-emerald',
        'accent_color': '#059669',
        'order': 11,
    },
    {
        'code': 'THEME_AMBER_SUN',
        'name': 'Golden Solar Accent Theme',
        'description': 'Energizing amber gold interactive styling compatible with both light and dark modes.',
        'category': Perk.Category.THEME,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.ACCENT_THEME,
        'coin_price': 120,
        'icon_class': 'fa-fire-flame-curved',
        'preview_css': 'theme-amber',
        'accent_color': '#d97706',
        'order': 12,
    },
    {
        'code': 'DASH_MODERN_MINIMAL',
        'name': 'Modern Glass Dashboard Style',
        'description': 'Subtle frosted borders and modern clean cards for your learner home dashboard.',
        'category': Perk.Category.THEME,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.DASHBOARD_STYLE,
        'coin_price': 100,
        'icon_class': 'fa-table-columns',
        'preview_css': 'dash-glass',
        'accent_color': '#6366f1',
        'order': 13,
    },

    # -------------------------------------------------------------
    # C. Learning Experience Perks
    # -------------------------------------------------------------
    {
        'code': 'TIMER_POMODORO_RUBY',
        'name': 'Ruby Red Timer Skin',
        'description': 'A high-contrast deep ruby red clock display and glowing ring for the study timer.',
        'category': Perk.Category.EXPERIENCE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.TIMER_SKIN,
        'coin_price': 60,
        'icon_class': 'fa-stopwatch-20',
        'preview_css': 'timer-ruby',
        'accent_color': '#e11d48',
        'order': 20,
    },
    {
        'code': 'TIMER_CYBER_MATRIX',
        'name': 'Matrix Green Timer Skin',
        'description': 'A sleek retro digital mono timer display with glowing green phosphor numerals.',
        'category': Perk.Category.EXPERIENCE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.TIMER_SKIN,
        'coin_price': 60,
        'icon_class': 'fa-stopwatch',
        'preview_css': 'timer-matrix',
        'accent_color': '#16a34a',
        'order': 21,
    },
    {
        'code': 'PROGRESS_CARD_SLEEK',
        'name': 'Gradient Pulse Progress Cards',
        'description': 'Gives your course progress cards an animated gradient stripe and sleek progress bar.',
        'category': Perk.Category.EXPERIENCE,
        'perk_type': Perk.PerkType.PERMANENT,
        'customization_slot': Perk.CustomizationSlot.CARD_STYLE,
        'coin_price': 70,
        'icon_class': 'fa-bars-progress',
        'preview_css': 'card-pulse',
        'accent_color': '#8b5cf6',
        'order': 22,
    },
    {
        'code': 'REUSABLE_FOCUS_TOKEN',
        'name': 'Study Energy Boost Flair',
        'description': 'A celebratory confetti burst and decorative study trophy marker for your session today. Reusable perk.',
        'category': Perk.Category.EXPERIENCE,
        'perk_type': Perk.PerkType.REUSABLE,
        'customization_slot': Perk.CustomizationSlot.NONE,
        'coin_price': 20,
        'icon_class': 'fa-bolt',
        'preview_css': 'reusable-flair',
        'accent_color': '#ec4899',
        'order': 23,
    },
]


class PerkService:
    """
    Centralized service for Perk catalog management, coin redemption,
    slot-based activation, and learner customization state retrieval.
    """

    @classmethod
    def ensure_default_perks(cls):
        """Ensures all 13 standard perks exist in the database with current metadata."""
        for pdata in DEFAULT_PERKS:
            Perk.objects.update_or_create(
                code=pdata['code'],
                defaults={
                    'name': pdata['name'],
                    'description': pdata['description'],
                    'category': pdata['category'],
                    'perk_type': pdata['perk_type'],
                    'customization_slot': pdata['customization_slot'],
                    'coin_price': pdata['coin_price'],
                    'icon_class': pdata['icon_class'],
                    'preview_css': pdata['preview_css'],
                    'accent_color': pdata['accent_color'],
                    'order': pdata['order'],
                    'is_active': True,
                }
            )

    @classmethod
    def get_learner_catalog(cls, learner):
        """
        Returns all active perks grouped by category, annotated with the learner's
        ownership status, active state, and purchase count.
        """
        cls.ensure_default_perks()

        owned_map = {}
        if learner and learner.is_authenticated:
            for lp in LearnerPerk.objects.filter(learner=learner).select_related('perk'):
                owned_map[lp.perk_id] = lp

        all_perks = Perk.objects.filter(is_active=True).order_by('category', 'order', 'coin_price')
        
        categories_dict = {
            Perk.Category.PROFILE: {'key': 'PROFILE', 'label': 'Profile Customization', 'icon': 'fa-user-pen', 'perks': []},
            Perk.Category.THEME: {'key': 'THEME', 'label': 'Interface Themes', 'icon': 'fa-palette', 'perks': []},
            Perk.Category.EXPERIENCE: {'key': 'EXPERIENCE', 'label': 'Learning Experience', 'icon': 'fa-wand-magic-sparkles', 'perks': []},
        }

        for perk in all_perks:
            ownership = owned_map.get(perk.id)
            is_owned = bool(ownership)
            is_active = bool(ownership and ownership.is_active)
            purchase_count = ownership.purchase_count if ownership else 0

            p_data = {
                'id': perk.id,
                'code': perk.code,
                'name': perk.name,
                'description': perk.description,
                'category': perk.category,
                'perk_type': perk.perk_type,
                'is_reusable': perk.perk_type == Perk.PerkType.REUSABLE,
                'customization_slot': perk.customization_slot,
                'coin_price': perk.coin_price,
                'icon_class': perk.icon_class,
                'preview_css': perk.preview_css,
                'accent_color': perk.accent_color,
                'is_owned': is_owned,
                'is_active': is_active,
                'purchase_count': purchase_count,
                'unlocked_at': ownership.unlocked_at if ownership else None,
            }
            if perk.category in categories_dict:
                categories_dict[perk.category]['perks'].append(p_data)

        return list(categories_dict.values())

    @classmethod
    @transaction.atomic
    def redeem_perk(cls, learner, perk_id: int):
        """
        Validates balance and rules, deducts coins atomically, logs CoinTransaction,
        and creates/updates LearnerPerk record.
        """
        if not learner or not learner.is_authenticated:
            return False, "Authentication required."

        perk = Perk.objects.select_for_update().filter(id=perk_id).first()
        if not perk:
            return False, "Perk not found."

        if not perk.is_active:
            return False, "This perk is currently unavailable for redemption."

        # Check existing ownership
        existing_lp = LearnerPerk.objects.select_for_update().filter(learner=learner, perk=perk).first()
        if existing_lp and perk.perk_type == Perk.PerkType.PERMANENT:
            return False, f"You have already unlocked '{perk.name}'."

        # Validate coin balance
        profile, _ = LearnerProfile.objects.select_for_update().get_or_create(user=learner)
        price = perk.coin_price

        if profile.coin_balance < price:
            return False, f"Insufficient coins. You have {profile.coin_balance} coins, but '{perk.name}' requires {price} coins."

        # Deduct coins
        new_balance = profile.coin_balance - price
        profile.coin_balance = new_balance
        profile.save(update_fields=['coin_balance'])

        # Create/Update ownership
        if existing_lp:
            existing_lp.purchase_count += 1
            existing_lp.coins_spent += price
            existing_lp.save(update_fields=['purchase_count', 'coins_spent'])
            lp = existing_lp
        else:
            # For slot-based customization, auto-activate if no active perk in this slot
            auto_activate = False
            if perk.customization_slot != Perk.CustomizationSlot.NONE:
                has_active = LearnerPerk.objects.filter(
                    learner=learner,
                    perk__customization_slot=perk.customization_slot,
                    is_active=True
                ).exists()
                if not has_active:
                    auto_activate = True

            lp = LearnerPerk.objects.create(
                learner=learner,
                perk=perk,
                coins_spent=price,
                is_active=auto_activate,
                last_activated_at=timezone.now() if auto_activate else None
            )

        # Log atomic CoinTransaction
        ref_id = f"PERK_{perk.code}_{lp.purchase_count}"
        CoinTransaction.objects.create(
            learner=learner,
            amount=-price,
            transaction_type=CoinTransaction.TransactionType.PERK_REDEMPTION,
            description=f"Unlocked Perk: {perk.name}",
            reference_type='PERK_REDEMPTION',
            reference_id=ref_id,
            balance_after=new_balance
        )

        return True, f"Successfully unlocked '{perk.name}' for {price} coins!"

    @classmethod
    @transaction.atomic
    def toggle_perk_activation(cls, learner, perk_id: int, activate: bool = None):
        """
        Activates or deactivates an unlocked perk for a learner.
        Enforces mutual exclusivity: only one perk per customization slot can be active.
        """
        lp = LearnerPerk.objects.select_for_update().filter(learner=learner, perk_id=perk_id).first()
        if not lp:
            return False, "You do not own this perk."

        perk = lp.perk
        target_state = not lp.is_active if activate is None else bool(activate)

        if target_state:
            # If activating and perk has a slot, deactivate any other active perk in this slot
            if perk.customization_slot != Perk.CustomizationSlot.NONE:
                LearnerPerk.objects.filter(
                    learner=learner,
                    perk__customization_slot=perk.customization_slot,
                    is_active=True
                ).exclude(id=lp.id).update(is_active=False)

            lp.is_active = True
            lp.last_activated_at = timezone.now()
            lp.save(update_fields=['is_active', 'last_activated_at'])
            return True, f"Activated '{perk.name}'."
        else:
            lp.is_active = False
            lp.save(update_fields=['is_active'])
            return True, f"Deactivated '{perk.name}'."

    @classmethod
    def get_learner_active_customizations(cls, user):
        """
        Returns a dictionary of currently active perks by customization slot.
        Used by templates and head context to apply user appearance styling.
        """
        if not user or not user.is_authenticated:
            return {}

        active_lps = LearnerPerk.objects.filter(
            learner=user,
            is_active=True
        ).select_related('perk')

        result = {
            'avatar_frame': None,
            'profile_bg': None,
            'profile_badge': None,
            'accent_theme': None,
            'dashboard_style': None,
            'timer_skin': None,
            'card_style': None,
        }

        for lp in active_lps:
            slot = lp.perk.customization_slot
            if slot == Perk.CustomizationSlot.AVATAR_FRAME:
                result['avatar_frame'] = lp.perk
            elif slot == Perk.CustomizationSlot.PROFILE_BG:
                result['profile_bg'] = lp.perk
            elif slot == Perk.CustomizationSlot.PROFILE_BADGE:
                result['profile_badge'] = lp.perk
            elif slot == Perk.CustomizationSlot.ACCENT_THEME:
                result['accent_theme'] = lp.perk
            elif slot == Perk.CustomizationSlot.DASHBOARD_STYLE:
                result['dashboard_style'] = lp.perk
            elif slot == Perk.CustomizationSlot.TIMER_SKIN:
                result['timer_skin'] = lp.perk
            elif slot == Perk.CustomizationSlot.CARD_STYLE:
                result['card_style'] = lp.perk

        return result

    @classmethod
    def get_learner_perks_summary(cls, learner):
        """
        Returns a summary for the learner dashboard and API.
        """
        if not learner or not learner.is_authenticated:
            return {
                'coin_balance': 0,
                'owned_count': 0,
                'total_available': Perk.objects.filter(is_active=True).count(),
                'recent_unlocked': None,
                'active_customizations': {},
            }

        profile = getattr(learner, 'learner_profile', None)
        coin_balance = profile.coin_balance if profile else 0

        owned_qs = LearnerPerk.objects.filter(learner=learner).select_related('perk')
        owned_count = owned_qs.count()
        recent = owned_qs.order_by('-unlocked_at').first()

        return {
            'coin_balance': coin_balance,
            'owned_count': owned_count,
            'total_available': Perk.objects.filter(is_active=True).count(),
            'recent_unlocked': {
                'id': recent.perk.id,
                'name': recent.perk.name,
                'icon_class': recent.perk.icon_class,
                'accent_color': recent.perk.accent_color,
                'category': recent.perk.get_category_display(),
                'unlocked_at': recent.unlocked_at.strftime("%b %d, %Y"),
            } if recent else None,
            'active_customizations': cls.get_learner_active_customizations(learner),
        }
