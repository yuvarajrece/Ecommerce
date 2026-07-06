from rest_framework.permissions import SAFE_METHODS, BasePermission


class IsAdmin(BasePermission):
    message = "Admin access required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_admin)


class IsCustomer(BasePermission):
    message = "Customer access required."

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_customer)


class IsAdminOrReadOnly(BasePermission):
    """Authenticated users may read; only admins may write."""

    message = "Admin access required to modify this resource."

    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        return request.method in SAFE_METHODS or request.user.is_admin


class IsOwnerOrAdmin(BasePermission):
    """Object-level guard: the object's owner or any admin may access it."""

    message = "You do not have permission to access this resource."

    def has_object_permission(self, request, view, obj):
        if request.user.is_admin:
            return True
        owner = getattr(obj, "user", None) or getattr(obj, "customer", None)
        return owner == request.user
