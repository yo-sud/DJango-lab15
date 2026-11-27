# Guía del extra Lab 14: comercio electrónico

## Cinco módulos de `src/shop/`

1. `filterProducts(products, query)`: filtra el catálogo por texto/categoría sin mutar la lista original.
2. `validateOrder(items, products)`: verifica forma, existencia del producto, cantidad positiva y stock suficiente; devuelve errores útiles.
3. `orderTotal(items)`: suma cantidades por precio unitario de manera predecible.
4. `createOrder(items, apiClient)`: adapta el carrito a `{items_data: [{product_id, quantity}]}` y delega el POST al cliente HTTP.
5. `useCheckout({items, apiClient, clearCart, navigate})`: coordina envío, estados ocupado/error, vaciado del carrito solo ante éxito y navegación a pedidos.

## Replay de pedidos

Para cada ejemplo de la guía original, anotar estado inicial de productos, entrada, resultado esperado y resultado real de los cinco módulos. Si la guía original no está disponible en el repositorio, usar estos casos explícitos:

- Carrito válido: producto 7 a S/ 12.50, cantidad 2; total S/ 25.00 y payload con dos unidades.
- Cantidad cero o negativa: rechazo sin POST.
- Cantidad mayor al stock: rechazo sin POST.
- API devuelve conflicto: conserva carrito y muestra error; no navega.
- API responde 201: limpia carrito y navega a `/orders`.

## Tabla de fallos de la IA

Documentar seis fallos reproducibles, con caso, salida defectuosa, riesgo y arreglo. Distinguir los defectos reales de cualquier ejemplo ilustrativo; nunca presentar una inferencia como salida de compuerta.

## Árbol de componentes y estado

```text
App
├── AuthProvider (usuario/token; localStorage)
├── CartProvider (items, conteo, subtotal; localStorage)
└── Header / CatalogPage / ProductDetailPage / CartPage / OrdersPage
    └── src/shop/ (reglas puras y coordinación checkout)
```

## Compuerta

Registrar literalmente comando, directorio, fecha, código de salida y salida completa antes y después. Antes de modificar módulos, ejecutar `npm run compuerta`; añadir el script y sus pruebas si no existe. Si la compuerta no existía antes, documentar «comando inexistente» como evidencia previa, no simular una ejecución anterior.

## Uso de IA

Una fila por pedido a asistente/agente: pedido, respuesta resumida, aceptado/rechazado, motivo y evidencia exacta (comando y resultado). El repositorio no incluye histórico conversacional, por lo que la tabla se completa con las solicitudes hechas durante el trabajo.
