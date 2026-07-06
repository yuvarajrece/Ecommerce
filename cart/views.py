from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from ecommerce_api.utils import success_response
from products.models import Product

from .models import Cart, CartItem
from .serializers import AddCartItemSerializer, CartSerializer, UpdateCartItemSerializer


def get_or_create_cart(user):
    cart, _ = Cart.objects.get_or_create(customer=user)
    return cart


class CartView(APIView):
    """
    GET    /api/v1/cart/  — retrieve the current user's cart.
    DELETE /api/v1/cart/  — remove all items from the cart.
    """

    permission_classes = (IsAuthenticated,)

    def get(self, request):
        cart = get_or_create_cart(request.user)
        return success_response(data=CartSerializer(cart).data)

    def delete(self, request):
        get_or_create_cart(request.user).items.all().delete()
        return success_response(message="Cart cleared.")


class CartItemView(APIView):
    """POST /api/v1/cart/items/ — add an item, incrementing quantity if it already exists."""

    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = AddCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart = get_or_create_cart(request.user)
        product = Product.objects.get(id=serializer.validated_data["product_id"])
        quantity = serializer.validated_data["quantity"]

        item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={"quantity": quantity},
        )

        if not created:
            new_quantity = item.quantity + quantity
            if product.stock < new_quantity:
                return success_response(
                    message=f"Cannot add {quantity} more — only {product.stock} in stock.",
                    status_code=status.HTTP_400_BAD_REQUEST,
                )
            item.quantity = new_quantity
            item.save(update_fields=["quantity"])

        return success_response(
            data=CartSerializer(cart).data,
            message="Item added to cart.",
            status_code=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class CartItemDetailView(APIView):
    """
    PATCH  /api/v1/cart/items/<item_id>/ — update item quantity.
    DELETE /api/v1/cart/items/<item_id>/ — remove item from cart.
    """

    permission_classes = (IsAuthenticated,)

    def _get_item(self, request, item_id):
        cart = get_or_create_cart(request.user)
        return get_object_or_404(CartItem, id=item_id, cart=cart)

    def patch(self, request, item_id):
        item = self._get_item(request, item_id)
        serializer = UpdateCartItemSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        new_quantity = serializer.validated_data["quantity"]
        if item.product.stock < new_quantity:
            return success_response(
                message=f"Only {item.product.stock} unit(s) available.",
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        item.quantity = new_quantity
        item.save(update_fields=["quantity"])
        return success_response(
            data=CartSerializer(get_or_create_cart(request.user)).data,
            message="Cart updated.",
        )

    def delete(self, request, item_id):
        self._get_item(request, item_id).delete()
        return success_response(
            data=CartSerializer(get_or_create_cart(request.user)).data,
            message="Item removed.",
        )
