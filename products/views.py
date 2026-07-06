from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated

from ecommerce_api.utils import success_response
from users.permissions import IsAdmin, IsAdminOrReadOnly

from .models import Category, Product
from .serializers import CategorySerializer, ProductListSerializer, ProductSerializer


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = (IsAuthenticated, IsAdminOrReadOnly)

    def destroy(self, request, *args, **kwargs):
        self.get_object().delete()
        return success_response(message="Category deleted.")


class ProductViewSet(viewsets.ModelViewSet):
    permission_classes = (IsAuthenticated, IsAdminOrReadOnly)
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("name", "description", "category__name")
    ordering_fields = ("price", "created_at", "name", "stock")
    ordering = ("-created_at",)

    def get_queryset(self):
        qs = Product.objects.select_related("category")
        if not self.request.user.is_admin:
            qs = qs.filter(is_active=True)
        return qs

    def get_serializer_class(self):
        if self.action == "list":
            return ProductListSerializer
        return ProductSerializer

    def destroy(self, request, *args, **kwargs):
        product = self.get_object()
        product.is_active = False
        product.save(update_fields=["is_active"])
        return success_response(message="Product deactivated.")

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated, IsAdmin])
    def all(self, request):
        """List all products including inactive ones (admin only)."""
        products = Product.objects.select_related("category").all()
        return success_response(data=ProductListSerializer(products, many=True).data)
