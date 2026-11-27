/* ──────────────────────────────────────────────
   src/services/apiClient.js
   Único sitio donde se configura Axios y la URL base de la API.
   ────────────────────────────────────────────── */

import axios from 'axios'

const baseURL = import.meta.env.VITE_API_URL || '/api'

const apiClient = axios.create({
  baseURL,
  timeout: 8000,
  headers: { 'Content-Type': 'application/json' },
})

const ACCESS_KEY = 'shop.access'
const REFRESH_KEY = 'shop.refresh'
let refreshRequest = null

export function setAuthTokens({ access, refresh }) {
  localStorage.setItem(ACCESS_KEY, access)
  localStorage.setItem(REFRESH_KEY, refresh)
}

export function clearAuthTokens() {
  localStorage.removeItem(ACCESS_KEY)
  localStorage.removeItem(REFRESH_KEY)
}

export function hasAuthTokens() {
  return Boolean(localStorage.getItem(ACCESS_KEY) || localStorage.getItem(REFRESH_KEY))
}

// Adjuntar token al authorization header si existe
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(ACCESS_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

apiClient.interceptors.response.use((response) => response, async (error) => {
  const request = error.config
  const isTokenRequest = request?.url?.includes('/token/')
  if (error.response?.status !== 401 || !request || request._retried || isTokenRequest) {
    return Promise.reject(error)
  }
  request._retried = true
  const refresh = localStorage.getItem(REFRESH_KEY)
  if (!refresh) {
    clearAuthTokens()
    window.dispatchEvent(new Event('auth:expired'))
    return Promise.reject(error)
  }
  try {
    if (!refreshRequest) {
      refreshRequest = axios.post(`${baseURL}/token/refresh/`, { refresh })
        .then(({ data }) => {
          localStorage.setItem(ACCESS_KEY, data.access)
          if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh)
          return data.access
        })
        .finally(() => { refreshRequest = null })
    }
    const access = await refreshRequest
    request.headers.Authorization = `Bearer ${access}`
    return apiClient(request)
  } catch (refreshError) {
    clearAuthTokens()
    window.dispatchEvent(new Event('auth:expired'))
    return Promise.reject(refreshError)
  }
})

/** DRF pagina las listas; devolvemos siempre un array a los servicios. */
export function unwrapCollection(data) {
  return Array.isArray(data) ? data : (data?.results ?? [])
}

/** Traduce errores de Axios a texto legible para la interfaz. */
export function describeError(err) {
  if (err.response) {
    const status = err.response.status
    const detail = err.response.data?.detail
      || err.response.data?.title
      || JSON.stringify(err.response.data)
    if (status === 400) {
      return `Error de validación: ${detail}`
    }
    if (status === 404) {
      return 'Recurso no encontrado.'
    }
    if (status >= 500) {
      return `Error del servidor (${status}).`
    }
    return `Error ${status}: ${detail}`
  }
  if (err.code === 'ECONNABORTED') {
    return 'La petición expiró (timeout). Verifica tu conexión.'
  }
  if (err.message === 'Canceled' || err.name === 'AbortError') {
    return null
  }
  return 'No se pudo conectar con el servidor. Verifica que esté encendido.'
}

export default apiClient
