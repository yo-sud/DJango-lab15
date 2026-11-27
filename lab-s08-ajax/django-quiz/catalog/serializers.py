from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from django.db import transaction
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Category, Order, OrderItem, Product


class CategorySerializer(serializers.ModelSerializer):
    """Categoría compacta, reutilizable dentro del producto."""

    class Meta:
        model = Category
        fields = ['id', 'name', 'description']
        read_only_fields = ['id']


class ProductSerializer(serializers.ModelSerializer):
    # Lectura: la categoría va anidada, así el listado no exige otra petición.
    category = CategorySerializer(read_only=True)
    # Escritura: el cliente envía sólo el id de la categoría.
    category_id = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all(),
        source='category',
        write_only=True,
    )
    # URL absoluta de la imagen, lista para usar en una etiqueta <img>.
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            'id',
            'name',
            'description',
            'price',
            'stock',
            'image',
            'image_url',
            'category',
            'category_id',
        ]
        read_only_fields = ['id']

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request is not None:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']
        read_only_fields = ['id']


class UserTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Issue access/refresh JWTs and include the signed-in user's public identity."""
    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


class OrderItemSerializer(serializers.ModelSerializer):
    """Línea de pedido con referencia al producto y subtotal."""

    class Meta:
        model = OrderItem
        fields = ['id', 'product', 'quantity', 'unit_price', 'line_total']
        read_only_fields = ['id', 'unit_price', 'line_total']

    line_total = serializers.SerializerMethodField()

    def get_line_total(self, obj):
        return float(obj.unit_price * obj.quantity)


class OrderSerializer(serializers.ModelSerializer):
    """Pedido con líneas anidadas y total calculado."""

    items = OrderItemSerializer(many=True, read_only=True)
    items_data = serializers.ListSerializer(
        child=serializers.DictField(),
        write_only=True,
        required=True,
    )
    total = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = ['id', 'user', 'created_at', 'updated_at', 'status', 'items', 'items_data', 'total']
        read_only_fields = ['id', 'user', 'created_at', 'updated_at', 'status', 'total']

    def get_total(self, obj):
        return float(sum(item.line_total for item in obj.items.all()))

    @transaction.atomic
    def create(self, validated_data):
        items_data = validated_data.pop('items_data')
        user = self.context['request'].user
        quantities = {}
        for item_data in items_data:
            try:
                product_id = int(item_data['product_id'])
                quantity = int(item_data['quantity'])
            except (KeyError, TypeError, ValueError):
                raise ValidationError({'detail': 'Cada línea requiere product_id y quantity válidos.'})
            if quantity < 1:
                raise ValidationError({'detail': 'La cantidad debe ser al menos 1.'})
            quantities[product_id] = quantities.get(product_id, 0) + quantity

        products = {}
        for product_id in sorted(quantities):
            try:
                product = Product.objects.select_for_update().get(pk=product_id)
            except Product.DoesNotExist:
                raise ValidationError({'detail': f'Producto {product_id} no encontrado.'})
            if product.stock < quantities[product_id]:
                raise ValidationError({
                    'detail': f'Stock insuficiente para {product.name}. Disponible: {product.stock}',
                    'product_id': product.pk,
                    'available': product.stock,
                })
            products[product_id] = product

        order = Order.objects.create(user=user, **validated_data)
        for product_id, quantity in quantities.items():
            product = products[product_id]
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                unit_price=product.price,
            )
            product.stock -= quantity
            product.save(update_fields=['stock'])

        return order
