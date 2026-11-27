import { Suspense, lazy, useContext, useEffect } from 'react'
import { createBrowserRouter, Navigate, Outlet, RouterProvider, useNavigate } from 'react-router-dom'
import { ExamList } from './pages/ExamList'
import { ExamCreate } from './pages/ExamCreate'
import CatalogPage from './pages/CatalogPage'
import ProductFormPage from './pages/ProductFormPage'
import { AuthProvider, AuthContext } from './context/AuthContext'
import { CartProvider } from './context/CartContext'
import Header from './components/Header'
import LoginPage from './pages/LoginPage'

/* ──────────────────────────────────────────────
   Carga diferida (lazy) de pantallas pesadas
   ────────────────────────────────────────────── */
const CartPage = lazy(() => import('./pages/CartPage'))
const OrdersPage = lazy(() => import('./pages/OrdersPage'))

/* ──────────────────────────────────────────────
   Guard: redirige a /login si no está autenticado
   ────────────────────────────────────────────── */
function AuthGuard() {
  const { isAuthenticated } = useContext(AuthContext)
  return isAuthenticated ? <Outlet /> : <Navigate to="/login" replace />
}

function AppLayout() {
  const navigate = useNavigate()
  useEffect(() => {
    const expired = () => navigate('/login', { replace: true })
    window.addEventListener('auth:expired', expired)
    return () => window.removeEventListener('auth:expired', expired)
  }, [navigate])
  return <><Header /><main className="app-main"><Outlet /></main></>
}

/* ──────────────────────────────────────────────
   Loading skeleton para Suspense
   ────────────────────────────────────────────── */
function LoadingSpinner() {
  return (
    <div className="card">
      <div className="skeleton">
        <div className="skeleton-line" />
        <div className="skeleton-line" />
        <div className="skeleton-line" />
      </div>
      <p>Cargando…</p>
    </div>
  )
}

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <CatalogPage /> },
      { path: 'products/new', element: <ProductFormPage /> },
      { path: 'products/:id/edit', element: <ProductFormPage /> },
      { path: 'exams', element: <ExamList /> },
      { path: 'exams/new', element: <ExamCreate /> },
      { path: 'login', element: <LoginPage /> },
      {
        element: <AuthGuard />,
        children: [
          { path: 'cart', element: <Suspense fallback={<LoadingSpinner />}><CartPage /></Suspense> },
          { path: 'orders', element: <Suspense fallback={<LoadingSpinner />}><OrdersPage /></Suspense> },
        ],
      },
    ],
  },
])

export default function App() {
  return (
    <AuthProvider>
      <CartProvider>
        <RouterProvider router={router} />
      </CartProvider>
    </AuthProvider>
  )
}
