from django.contrib import admin
from .models import Zone, UploadSession, WUA, TC, Village, OMS, KhasraDetails, Farmer


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    """Admin interface for Zone model."""
    list_display = ['zone_eng', 'zone_hn', 'created_at', 'updated_at']
    search_fields = ['zone_eng', 'zone_hn']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['zone_eng']


@admin.register(UploadSession)
class UploadSessionAdmin(admin.ModelAdmin):
    """Admin interface for UploadSession model."""
    list_display = ['filename', 'uploaded_by', 'zone', 'wua', 'status', 'created_at']
    list_filter = ['status', 'zone', 'created_at']
    search_fields = ['filename', 'uploaded_by__username']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    autocomplete_fields = ['zone', 'wua']


@admin.register(WUA)
class WUAAdmin(admin.ModelAdmin):
    """Admin interface for WUA model."""
    list_display = ['wua_eng', 'wua_hn', 'zone', 'total_tc', 'created_at']
    list_filter = ['zone']
    search_fields = ['wua_eng', 'wua_hn', 'zone__zone_eng']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['zone', 'wua_eng']
    autocomplete_fields = ['zone']


@admin.register(TC)
class TCAdmin(admin.ModelAdmin):
    """Admin interface for TC model."""
    list_display = ['tc_eng', 'tc_hn', 'wua', 'created_at']
    list_filter = ['wua__zone']
    search_fields = ['tc_eng', 'tc_hn', 'wua__wua_eng']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['wua', 'tc_eng']
    autocomplete_fields = ['wua']


@admin.register(Village)
class VillageAdmin(admin.ModelAdmin):
    """Admin interface for Village model."""
    list_display = ['village_eng', 'village_hn', 'tc', 'created_at']
    list_filter = ['tc__wua__zone']
    search_fields = ['village_eng', 'village_hn', 'tc__tc_eng']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['tc', 'village_eng']
    autocomplete_fields = ['tc']


@admin.register(OMS)
class OMSAdmin(admin.ModelAdmin):
    """Admin interface for OMS model."""
    list_display = ['oms_eng', 'oms_hn', 'village', 'raw_oms', 'created_at']
    list_filter = ['village__tc__wua__zone']
    search_fields = ['oms_eng', 'oms_hn', 'village__village_eng', 'raw_oms']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['village', 'oms_eng']
    autocomplete_fields = ['village']


@admin.register(KhasraDetails)
class KhasraDetailsAdmin(admin.ModelAdmin):
    """Admin interface for KhasraDetails model."""
    list_display = ['khasra_no', 'oms', 'area_hectar', 'farmer_count', 'created_at']
    list_filter = ['oms__village__tc__wua__zone', 'oms']
    search_fields = ['khasra_no', 'oms__oms_eng', 'oms__oms_hn']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['oms', 'khasra_no']
    autocomplete_fields = ['oms']
    
    def farmer_count(self, obj):
        """Display the number of farmers associated with this khasra."""
        return obj.farmers.count()
    farmer_count.short_description = 'Number of Farmers'


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    """Admin interface for Farmer model."""
    list_display = ['farmer_code', 'name_eng', 'name_hn', 'oms_code', 'get_khasra_no', 'get_area_ha', 'created_at']
    list_filter = ['oms_code__village__tc__wua__zone']
    search_fields = ['farmer_code', 'name_eng', 'name_hn', 'khasra_id__khasra_no', 'oms_code__oms_eng']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['farmer_code']
    autocomplete_fields = ['oms_code', 'khasra_id']
    
    def get_khasra_no(self, obj):
        """Display khasra number from related KhasraDetails."""
        return obj.khasra_id.khasra_no if obj.khasra_id else '-'
    get_khasra_no.short_description = 'Khasra No'
    get_khasra_no.admin_order_field = 'khasra_id__khasra_no'
    
    def get_area_ha(self, obj):
        """Display area in hectares from related KhasraDetails."""
        return obj.khasra_id.area_hectar if obj.khasra_id else 0
    get_area_ha.short_description = 'Area (ha)'
    get_area_ha.admin_order_field = 'khasra_id__area_hectar'
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('farmer_code', 'name_eng', 'name_hn', 'oms_code')
        }),
        ('Land Details', {
            'fields': ('khasra_id',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
