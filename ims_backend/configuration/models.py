from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator


class Zone(models.Model):
    """
    Represents a geographical zone in the irrigation management system.
    Each zone can contain multiple Water Users Associations (WUAs).
    This table contains 4 fixed entries that are pre-seeded.
    """
    zone_eng = models.CharField(
        max_length=200,
        default='',
        help_text="Zone name in English"
    )
    zone_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Zone name in Hindi"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_zone'
        ordering = ['zone_eng']
        verbose_name = 'Zone'
        verbose_name_plural = 'Zones'
        indexes = [
            models.Index(fields=['zone_eng'], name='idx_zone_eng'),
        ]

    def __str__(self):
        return self.zone_eng


class UploadSession(models.Model):
    """
    Tracks each Excel file upload session.
    Links imported data to specific zone and optionally to a WUA.
    Used for audit trail and data traceability.
    """
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]

    filename = models.CharField(
        max_length=255, 
        help_text="Name of the uploaded Excel file"
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='upload_sessions',
        help_text="User who uploaded the file"
    )
    zone = models.ForeignKey(
        Zone,
        on_delete=models.CASCADE,
        related_name='upload_sessions',
        help_text="Zone associated with this upload"
    )
    wua = models.ForeignKey(
        'WUA',
        on_delete=models.CASCADE,
        related_name='upload_sessions',
        null=True,
        blank=True,
        help_text="Optional: WUA associated with this upload"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current status of the upload"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_upload_session'
        ordering = ['-created_at']
        verbose_name = 'Upload Session'
        verbose_name_plural = 'Upload Sessions'
        indexes = [
            models.Index(fields=['-created_at'], name='idx_upload_created'),
            models.Index(fields=['status'], name='idx_upload_status'),
            models.Index(fields=['zone'], name='idx_upload_zone'),
        ]

    def __str__(self):
        return f"{self.filename} - {self.zone.zone_eng} ({self.status})"


class WUA(models.Model):
    """
    Water Users Association - manages water distribution within a zone.
    Each WUA belongs to a specific zone and can contain multiple Tertiary Canals (TCs).
    """
    wua_eng = models.CharField(
        max_length=200,
        default='',
        help_text="WUA name in English"
    )
    wua_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="WUA name in Hindi"
    )
    total_tc = models.PositiveIntegerField(
        default=0,
        help_text="Total number of Tertiary Canals under this WUA"
    )
    zone = models.ForeignKey(
        Zone,
        on_delete=models.CASCADE,
        related_name='wuas',
        help_text="Zone to which this WUA belongs"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_wua'
        ordering = ['zone', 'wua_eng']
        verbose_name = 'Water Users Association'
        verbose_name_plural = 'Water Users Associations'
        indexes = [
            models.Index(fields=['zone', 'wua_eng'], name='idx_wua_zone_eng'),
        ]

    def __str__(self):
        return f"{self.wua_eng} - {self.zone.zone_eng}"


class TC(models.Model):
    """
    Tertiary Canal - distributes water from WUA to villages.
    Each TC belongs to a specific WUA and can serve multiple villages.
    """
    tc_eng = models.CharField(
        max_length=200,
        default='',
        help_text="TC name in English"
    )
    tc_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="TC name in Hindi"
    )
    wua = models.ForeignKey(
        WUA,
        on_delete=models.CASCADE,
        related_name='tcs',
        help_text="WUA to which this TC belongs"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_tc'
        ordering = ['wua', 'tc_eng']
        verbose_name = 'Tertiary Canal'
        verbose_name_plural = 'Tertiary Canals'
        indexes = [
            models.Index(fields=['wua', 'tc_eng'], name='idx_tc_wua_eng'),
        ]

    def __str__(self):
        return f"{self.tc_eng} - {self.wua.wua_eng}"


class Village(models.Model):
    """
    Village - represents a village served by a Tertiary Canal.
    Each village belongs to a specific TC and can have multiple OMS sections.
    """
    village_eng = models.CharField(
        max_length=200,
        default='',
        help_text="Village name in English"
    )
    village_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Village name in Hindi"
    )
    tc = models.ForeignKey(
        TC,
        on_delete=models.CASCADE,
        related_name='villages',
        help_text="Tertiary Canal serving this village"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_village'
        ordering = ['tc', 'village_eng']
        verbose_name = 'Village'
        verbose_name_plural = 'Villages'
        indexes = [
            models.Index(fields=['tc', 'village_eng'], name='idx_village_tc_eng'),
        ]

    def __str__(self):
        return f"{self.village_eng} - {self.tc.tc_eng}"


class OMS(models.Model):
    """
    Operation & Maintenance Section - manages irrigation infrastructure in a village.
    Each OMS belongs to a specific village and can have multiple farmers.
    """
    oms_eng = models.CharField(
        max_length=200,
        default='',
        help_text="OMS name in English"
    )
    oms_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="OMS name in Hindi"
    )
    raw_oms = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Raw OMS data from import (if applicable)"
    )
    village = models.ForeignKey(
        Village,
        on_delete=models.CASCADE,
        related_name='oms_sections',
        help_text="Village to which this OMS belongs"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_oms'
        ordering = ['village', 'oms_eng']
        verbose_name = 'Operation & Maintenance Section'
        verbose_name_plural = 'Operation & Maintenance Sections'
        indexes = [
            models.Index(fields=['village', 'oms_eng'], name='idx_oms_village_eng'),
        ]

    def __str__(self):
        return f"{self.oms_eng} - {self.village.village_eng}"


class KhasraDetails(models.Model):
    """
    KhasraDetails - represents land parcel (khasra) information.
    Each khasra is unique per OMS (khasra_no + oms combination).
    Multiple farmers from the same OMS can be associated with the same khasra.
    """
    khasra_no = models.CharField(
        max_length=100,
        help_text="Khasra number (land parcel identifier)"
    )
    oms = models.ForeignKey(
        OMS,
        on_delete=models.CASCADE,
        related_name='khasras',
        help_text="OMS to which this khasra belongs"
    )
    area_hectar = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        validators=[MinValueValidator(0)],
        help_text="Total land area in hectares for this khasra"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_khasra_details'
        ordering = ['oms', 'khasra_no']
        verbose_name = 'Khasra Detail'
        verbose_name_plural = 'Khasra Details'
        unique_together = [['khasra_no', 'oms']]
        indexes = [
            models.Index(fields=['khasra_no'], name='idx_khasra_no'),
            models.Index(fields=['oms'], name='idx_khasra_oms'),
        ]

    def __str__(self):
        return f"Khasra {self.khasra_no} ({self.oms.oms_eng}) - {self.area_hectar} ha"


class Farmer(models.Model):
    """
    Farmer - represents a farmer registered in the irrigation system.
    Each farmer belongs to one OMS and is associated with a khasra (land parcel).
    """
    farmer_code = models.CharField(
        max_length=100,
        unique=True,
        default='',
        help_text="Unique farmer code/identifier"
    )
    name_eng = models.CharField(
        max_length=200,
        default='',
        help_text="Farmer name in English"
    )
    name_hn = models.CharField(
        max_length=200,
        blank=True,
        null=True,
        help_text="Farmer name in Hindi"
    )
    khasra_id = models.ForeignKey(
        KhasraDetails,
        on_delete=models.CASCADE,
        related_name='farmers',
        null=True,
        blank=True,
        help_text="Khasra (land parcel) associated with this farmer"
    )
    oms_code = models.ForeignKey(
        OMS,
        on_delete=models.CASCADE,
        related_name='farmers',
        help_text="OMS to which this farmer belongs"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'configure_farmer'
        ordering = ['oms_code', 'name_eng']
        verbose_name = 'Farmer'
        verbose_name_plural = 'Farmers'
        indexes = [
            models.Index(fields=['oms_code'], name='idx_farmer_oms'),
            models.Index(fields=['khasra_id'], name='idx_farmer_khasra'),
            models.Index(fields=['farmer_code'], name='idx_farmer_code'),
        ]

    def __str__(self):
        khasra_info = f"Khasra: {self.khasra_id.khasra_no}" if self.khasra_id else "No Khasra"
        return f"{self.name_eng} ({self.farmer_code}) - {khasra_info}"
