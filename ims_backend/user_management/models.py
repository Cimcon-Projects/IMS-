from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.utils import timezone


class Role(models.Model):
    name = models.CharField(max_length=50, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "roles"

    def __str__(self):
        return self.name

    def can_access(self, path: str) -> bool:
        """
        Access policy:
        - If this role has 0 mapped permissions => allow all endpoints.
        - If this role has any mapped permission(s) => allow only endpoints explicitly mapped.
        """
        if not path:
            return False
        # If no mappings, full access
        if not self.permissions.exists():
            return True
        # If any mapping exists, restrict to mapped endpoints only
        return self.permissions.filter(path=path).exists()


class Permission(models.Model):
    path = models.CharField(max_length=200, unique=True)
    roles = models.ManyToManyField(Role, related_name="permissions", blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "permissions"

    def __str__(self):
        return self.path


class CustomUserManager(UserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The email must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        # Ensure a hashed password is always set
        if password:
            user.set_password(password)
        else:
            user.set_password("saurabh@123")
        user.save(using=self._db)
        return user

    # No create_superuser here; authorization is role/permission based only.


class User(AbstractUser):
    name = models.CharField(max_length=100, blank=True)
    email = models.EmailField(unique=True)
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True, related_name="users")
    # is_active is inherited from AbstractUser (BooleanField(default=True))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = CustomUserManager()

    def __str__(self):
        return self.name or self.email or self.username

    def _generate_username_from_name(self):
        base = (self.name or "").strip().lower().replace(" ", ".")
        if not base:
            if self.email:
                base = self.email.split("@")[0].lower()
            else:
                base = "user"
        candidate = base
        idx = 1
        Model = self.__class__
        while Model.objects.filter(username=candidate).exists():
            idx += 1
            candidate = f"{base}.{idx}"
        return candidate

    def save(self, *args, **kwargs):
        is_new = self._state.adding

        # Auto-generate username from name on create if missing
        if is_new and not self.username:
            self.username = self._generate_username_from_name()

        if is_new:
            if not self.password:
                self.set_password("saurabh@123")
            else:
                # Guard against saving a raw password by hashing if it looks unhashed
                if not (
                    self.password.startswith("pbkdf2_")
                    or self.password.startswith("argon2$")
                    or self.password.startswith("bcrypt$")
                    or self.password.startswith("md5$")
                    or self.password.startswith("sha1$")
                ):
                    self.set_password(self.password)
                    
        # Keep updated_at fresh
        self.updated_at = timezone.now()
        super().save(*args, **kwargs)

    def has_path_access(self, path: str) -> bool:
        """
        Delegate to role policy. If user has no role, deny by default.
        """
        if not self.role:
            return False
        return self.role.can_access(path)


@receiver(post_migrate)
def ensure_default_roles(sender, **kwargs):
    """
    Ensure the three predefined roles are present:
    - Administrator
    - Operator
    - Viewer
    """
    # Guard to only run inside this app's migrations
    app_label = sender.label if hasattr(sender, "label") else None
    if app_label != "user_management":
        return

    defaults = ["Administrator", "Operator", "Viewer"]
    for role_name in defaults:
        Role.objects.get_or_create(name=role_name, defaults={"is_active": True})