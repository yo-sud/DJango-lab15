import apiClient from './apiClient'
import { setAuthTokens } from './apiClient'

/** Iniciar sesión y devolver { user, token }. */
export async function login(username, password) {
  const response = await apiClient.post('/token/', { username, password })
  setAuthTokens(response.data)
  return response.data.user
}
