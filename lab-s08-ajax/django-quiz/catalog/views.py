from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import viewsets
from rest_framework.filters import SearchFilter
from rest_framework.permissions import IsAuthenticated, SAFE_METHODS, BasePermission
from rest_framework.response import Response

from .models import Category, Product, Order, OrderItem
from .serializers import CategorySerializer, OrderSerializer, ProductSerializer


class CatalogPermission(BasePermission):
    """Anyone may browse; only shop staff may change catalog data."""
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class CategoryViewSet(viewsets.ModelViewSet):
    """CRUD de categorías para alimentar el filtro del catálogo."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    search_fields = ['name']
    filter_backends = [SearchFilter]
    permission_classes = [CatalogPermission]


class ProductViewSet(viewsets.ModelViewSet):
    """CRUD de productos con la categoría anidada en cada respuesta."""

    queryset = Product.objects.select_related('category').all()
    serializer_class = ProductSerializer
    filterset_fields = ['category']
    search_fields = ['name', 'description']
    filter_backends = [DjangoFilterBackend, SearchFilter]
    permission_classes = [CatalogPermission]


class OrderViewSet(viewsets.ModelViewSet):
    """Pedidos del usuario autenticado: solo puede ver y crear los suyos."""

    serializer_class = OrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).prefetch_related('items__product')

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def list(self, request, *args, **kwargs):
        orders = self.get_queryset().order_by('-created_at')
        serializer = self.get_serializer(orders, many=True)
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        # The OrderSerializer's create method handles stock deduction
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()
        # Reload order with items prefetched for the response serializer
        order = Order.objects.prefetch_related('items').get(id=order.id)
        return Response(self.get_serializer(order).data, status=201)
