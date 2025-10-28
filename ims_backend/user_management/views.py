from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db import IntegrityError
from django.contrib.auth import authenticate, login as django_login
from .models import User, Role
import json

def index(request):
    return HttpResponse("User Management")

@csrf_exempt
@require_http_methods(["POST"])
def create_user(request):
    """
    POST /user_management/users/

    Request JSON (either provide 'name' OR provide 'first_name' and 'last_name'):
    {
      "name": "John Doe",
      "email": "john.doe@example.com",
      "role": "Operator"
    }
    - OR -
    {
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@example.com",
      "role": "Operator"
    }

    Success (201):
    {
      "id": 7,
      "name": "John Doe",
      "first_name": "John",
      "last_name": "Doe",
      "email": "john.doe@example.com",
      "username": "john.doe",
      "role": "Operator"
    }
    """
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    role_name = (data.get("role") or "").strip()

    # Allow explicit first_name/last_name too
    first_name = (data.get("first_name") or "").strip()
    last_name = (data.get("last_name") or "").strip()

    # Derive first/last from 'name' if not provided
    if not first_name and not last_name and name:
        parts = [p for p in name.split() if p]
        if len(parts) == 1:
            first_name = parts[0]
            last_name = ""
        elif len(parts) >= 2:
            first_name = parts[0]
            last_name = " ".join(parts[1:])

    # Validate required fields
    if not email or not role_name or not (name or first_name):
        return JsonResponse(
            {"error": "Provide 'email', 'role' and either 'name' or 'first_name'"},
            status=400,
        )

    # If 'name' still empty, build from first/last
    if not name:
        name = f"{first_name} {last_name}".strip()

    try:
        role = Role.objects.get(name=role_name)
    except Role.DoesNotExist:
        return JsonResponse({"error": f"Role '{role_name}' not found"}, status=404)

    try:
        user = User(
            name=name,
            email=email,
            role=role,
            is_active=True,
            first_name=first_name,
            last_name=last_name,
        )
        # Create user so that username is auto-generated in model.save()
        user.save()

        # Set default password to "<first-part-of-username>@123"
        prefix = (user.username or "").split(".", 1)[0] or "user"
        default_password = f"{prefix}@123"
        user.set_password(default_password)
        user.save()
    except IntegrityError:
        return JsonResponse({"error": "Email already exists"}, status=409)

    return JsonResponse(
        {
            "id": user.id,
            "name": user.name,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "username": user.username,
            "role": role.name,
        },
        status=201,
    )

@csrf_exempt
@require_http_methods(["POST"])
def login_user(request):
    """
    POST /user_management/login/
    {
      "username": "john.doe",     // can be username or email
      "password": "********"
    }

    Success (200):
    {
      "id": 7,
      "name": "John Doe",
      "email": "john.doe@example.com",
      "username": "john.doe",
      "role": "Operator"
    }
    """
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    supplied = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    if not supplied or not password:
        return JsonResponse({"error": "Username and password are required"}, status=400)

    # Resolve to email (AUTH_USER_MODEL uses email as USERNAME_FIELD)
    email_to_auth = None
    try:
        if "@" in supplied:
            # looks like email
            email_to_auth = supplied
            user_qs = User.objects.filter(email__iexact=supplied)
        else:
            # treat as username
            user_obj = User.objects.get(username__iexact=supplied)
            email_to_auth = user_obj.email
            user_qs = User.objects.filter(pk=user_obj.pk)
    except User.DoesNotExist:
        return JsonResponse({"error": "Invalid credentials"}, status=401)

    user = authenticate(request, username=email_to_auth, password=password)
    if user is None:
        return JsonResponse({"error": "Invalid credentials"}, status=401)
    if not user.is_active:
        return JsonResponse({"error": "User is inactive"}, status=403)

    # Optional: create session
    try:
        django_login(request, user)
    except Exception:
        pass

    return JsonResponse(
        {
            "id": user.id,
            "name": user.name or f"{user.first_name} {user.last_name}".strip() or user.username,
            "email": user.email,
            "username": user.username,
            "role": user.role.name if user.role else None,
        },
        status=200,
    )

@csrf_exempt
@require_http_methods(["POST"])
def guest_login(request):
    """
    POST /user_management/guest-login/
    No body required - creates a guest session with Viewer role
    
    Success (200):
    {
      "id": null,
      "name": "Guest",
      "email": "guest@system.local",
      "username": "guest",
      "role": "Viewer"
    }
    """
    try:
        # Get or create Viewer role
        viewer_role, created = Role.objects.get_or_create(
            name="Viewer", 
            defaults={"is_active": True}
        )
        
        # Return guest user data without creating actual user
        guest_data = {
            "id": None,
            "name": "Guest",
            "email": "guest@system.local",
            "username": "guest",
            "role": "Viewer"
        }
        
        return JsonResponse(guest_data, status=200)
        
    except Exception as e:
        return JsonResponse({"error": "Guest login failed"}, status=500)

@require_http_methods(["GET"])
def get_all_users(request):
    """
    GET /user_management/users/
    
    Returns all users with their details (name, email, role)
    
    Success (200):
    {
      "users": [
        {
          "id": 1,
          "name": "John Doe",
          "email": "john.doe@example.com",
          "role": "Operator"
        },
        {
          "id": 2,
          "name": "Jane Smith",
          "email": "jane.smith@example.com",
          "role": "Admin"
        }
      ]
    }
    """
    try:
        # Get all active users with their roles
        users = User.objects.filter(is_active=True).select_related('role')
        
        users_data = []
        for user in users:
            # Build name from available fields
            name = user.name
            if not name:
                name = f"{user.first_name} {user.last_name}".strip()
            if not name:
                name = user.username or "Unknown"
            
            user_data = {
                "id": user.id,
                "name": name,
                "email": user.email,
                "role": user.role.name if user.role else "No Role"
            }
            users_data.append(user_data)
        
        return JsonResponse({"users": users_data}, status=200)
        
    except Exception as e:
        return JsonResponse({"error": "Failed to retrieve users"}, status=500)

@csrf_exempt
@require_http_methods(["PUT"])
def update_user(request, user_id):
    """
    PUT /user_management/users/{user_id}/
    
    Request JSON (either provide 'name' OR provide 'first_name' and 'last_name'):
    {
      "name": "John Doe Updated",
      "email": "john.doe.updated@example.com",
      "role": "Admin"
    }
    - OR -
    {
      "first_name": "John",
      "last_name": "Doe Updated",
      "email": "john.doe.updated@example.com",
      "role": "Admin"
    }
    
    Success (200):
    {
      "id": 7,
      "name": "John Doe Updated",
      "first_name": "John",
      "last_name": "Doe Updated",
      "email": "john.doe.updated@example.com",
      "username": "john.doe.updated",
      "role": "Admin"
    }
    """
    try:
        data = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON"}, status=400)

    # Get the user to update
    try:
        user = User.objects.get(id=user_id, is_active=True)
    except User.DoesNotExist:
        return JsonResponse({"error": "User not found"}, status=404)

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    role_name = (data.get("role") or "").strip()

    # Allow explicit first_name/last_name too
    first_name = (data.get("first_name") or "").strip()
    last_name = (data.get("last_name") or "").strip()

    # Derive first/last from 'name' if not provided
    if not first_name and not last_name and name:
        parts = [p for p in name.split() if p]
        if len(parts) == 1:
            first_name = parts[0]
            last_name = ""
        elif len(parts) >= 2:
            first_name = parts[0]
            last_name = " ".join(parts[1:])

    # Validate required fields
    if not email or not role_name or not (name or first_name):
        return JsonResponse(
            {"error": "Provide 'email', 'role' and either 'name' or 'first_name'"},
            status=400,
        )

    # If 'name' still empty, build from first/last
    if not name:
        name = f"{first_name} {last_name}".strip()

    # Get the role
    try:
        role = Role.objects.get(name=role_name)
    except Role.DoesNotExist:
        return JsonResponse({"error": f"Role '{role_name}' not found"}, status=404)

    # Store old values for comparison
    old_name = user.name
    old_email = user.email

    try:
        # Update user fields
        user.name = name
        user.email = email
        user.role = role
        user.first_name = first_name
        user.last_name = last_name
        
        # Check if name or email changed - if so, regenerate username and password
        if old_name != name or old_email != email:
            # Generate new username from the updated name (same logic as create_user)
            user.username = user._generate_username_from_name()
            
        # Save the user (this will update the username if it changed)
        user.save()
        
        # If name or email changed, update password to match new username
        if old_name != name or old_email != email:
            # Set new default password based on new username (same logic as create_user)
            prefix = (user.username or "").split(".", 1)[0] or "user"
            default_password = f"{prefix}@123"
            user.set_password(default_password)
            user.save()

    except IntegrityError:
        return JsonResponse({"error": "Email already exists"}, status=409)

    return JsonResponse(
        {
            "id": user.id,
            "name": user.name,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "username": user.username,
            "role": role.name,
        },
        status=200,
    )