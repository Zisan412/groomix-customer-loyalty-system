const API_BASE_URL = import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '');
const REFRESH_TOKEN_KEY = 'groomix-refresh-token';

let accessToken = null;
let refreshToken = null;
let refreshTokenRemembered = false;
let refreshPromise = null;
const authExpirationListeners = new Set();

export class ApiError extends Error {
  constructor(message, status = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function getApiUrl(path) {
  if (!API_BASE_URL) {
    throw new ApiError('The API URL is not configured. Set VITE_API_BASE_URL in the frontend environment.');
  }
  return `${API_BASE_URL}${path.startsWith('/') ? path : `/${path}`}`;
}

function getRefreshToken() {
  if (refreshToken) return refreshToken;

  try {
    const storedToken = window.sessionStorage.getItem(REFRESH_TOKEN_KEY);
    if (storedToken) {
      refreshToken = storedToken;
      refreshTokenRemembered = true;
    }
    return refreshToken;
  } catch {
    throw new ApiError('Browser session storage is unavailable. Sign-in cannot be restored.');
  }
}

function setTokens(tokens, remember) {
  if (!tokens || typeof tokens.access !== 'string' || typeof tokens.refresh !== 'string') {
    throw new ApiError('The authentication response did not contain the expected JWT tokens.');
  }

  try {
    if (remember) {
      window.sessionStorage.setItem(REFRESH_TOKEN_KEY, tokens.refresh);
    } else {
      window.sessionStorage.removeItem(REFRESH_TOKEN_KEY);
    }
  } catch {
    throw new ApiError('Browser session storage is unavailable. The session could not be saved.');
  }

  accessToken = tokens.access;
  refreshToken = tokens.refresh;
  refreshTokenRemembered = remember;
}

function clearTokens() {
  accessToken = null;
  refreshToken = null;
  refreshTokenRemembered = false;

  try {
    window.sessionStorage.removeItem(REFRESH_TOKEN_KEY);
  } catch {
    throw new ApiError('The session ended, but its remembered token could not be cleared from this browser.');
  }
}

function notifyAuthExpired() {
  for (const listener of authExpirationListeners) listener();
}

function expireAuth() {
  let cleanupError = null;
  try {
    clearTokens();
  } catch (error) {
    cleanupError = error;
  }
  notifyAuthExpired();
  if (cleanupError) throw cleanupError;
}

function responseErrorMessage(data, status) {
  if (typeof data?.detail === 'string') return data.detail;
  if (typeof data === 'string' && data) return data;

  if (data && typeof data === 'object') {
    const messages = Object.entries(data).flatMap(([field, value]) => {
      const fieldMessages = Array.isArray(value) ? value : [value];
      return fieldMessages
        .filter((message) => typeof message === 'string')
        .map((message) => field === 'non_field_errors' ? message : `${field}: ${message}`);
    });
    if (messages.length) return messages.join(' ');
  }

  return `The request failed with status ${status}.`;
}

async function send(path, { method = 'GET', body, authenticated = false } = {}) {
  const headers = { Accept: 'application/json' };
  const requestBody = typeof body === 'function' ? body() : body;
  const url = getApiUrl(path);
  if (requestBody !== undefined) headers['Content-Type'] = 'application/json';
  if (authenticated && accessToken) headers.Authorization = `Bearer ${accessToken}`;

  let response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: requestBody === undefined ? undefined : JSON.stringify(requestBody),
    });
  } catch {
    throw new ApiError('Unable to reach the Groomix API. Check the service and VITE_API_BASE_URL.');
  }

  let responseText;
  try {
    responseText = await response.text();
  } catch {
    throw new ApiError('Unable to read the response from the Groomix API.', response.status);
  }
  let data = null;
  if (responseText) {
    try {
      data = JSON.parse(responseText);
    } catch {
      if (response.ok) {
        throw new ApiError('The API returned an invalid response.', response.status);
      }
    }
  }

  return { response, data };
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise;

  refreshPromise = (async () => {
    const currentRefreshToken = getRefreshToken();
    if (!currentRefreshToken) {
      expireAuth();
      throw new ApiError('Your session has expired. Please sign in again.', 401);
    }

    const remember = refreshTokenRemembered;
    const { response, data } = await send('/auth/refresh/', {
      method: 'POST',
      body: { refresh: currentRefreshToken },
    });

    if (!response.ok) {
      const error = new ApiError(responseErrorMessage(data, response.status), response.status);
      if (response.status === 400 || response.status === 401) expireAuth();
      throw error;
    }

    setTokens(data, remember);
    return data.access;
  })();

  try {
    return await refreshPromise;
  } finally {
    refreshPromise = null;
  }
}

async function request(path, { method = 'GET', body, authenticated = true, retryUnauthorized = true } = {}) {
  let result = await send(path, { method, body, authenticated });

  if (result.response.status === 401 && authenticated && retryUnauthorized) {
    await refreshAccessToken();
    result = await send(path, { method, body, authenticated });
    if (result.response.status === 401) {
      expireAuth();
    }
  }

  if (!result.response.ok) {
    throw new ApiError(responseErrorMessage(result.data, result.response.status), result.response.status);
  }
  return result.data;
}

export function apiRequest(path, options) {
  return request(path, options);
}

function validateUser(user) {
  if (!user || !['ADMIN', 'WHOLESALER'].includes(user.role)) {
    throw new ApiError('The authentication response did not contain a valid Groomix user role.');
  }
  return user;
}

export function subscribeToAuthExpiration(listener) {
  authExpirationListeners.add(listener);
  return () => authExpirationListeners.delete(listener);
}

export const authApi = {
  async login(credentials, { remember = false } = {}) {
    const { response, data } = await send('/auth/login/', {
      method: 'POST',
      body: credentials,
    });
    if (!response.ok) {
      throw new ApiError(responseErrorMessage(data, response.status), response.status);
    }

    validateUser(data?.user);
    setTokens(data, remember);
    return data.user;
  },

  async register(registration) {
    const { response, data } = await send('/auth/register/', {
      method: 'POST',
      body: registration,
    });
    if (!response.ok) {
      throw new ApiError(responseErrorMessage(data, response.status), response.status);
    }
    if (!data || typeof data.email !== 'string') {
      throw new ApiError('The registration response did not confirm the created account.');
    }
    return data;
  },

  async currentUser() {
    return validateUser(await request('/auth/me/'));
  },

  async restoreSession() {
    if (!getRefreshToken()) return null;
    await refreshAccessToken();
    return validateUser(await request('/auth/me/'));
  },

  async getSecurityQuestion() {
    return request('/auth/security-question/');
  },

  async setSecurityQuestion(question, answer) {
    return request('/auth/security-question/', {
      method: 'PUT',
      body: { question, answer },
    });
  },

  async startPasswordReset(email) {
    return request('/auth/password-reset/question/', {
      method: 'POST',
      body: { email },
      authenticated: false,
    });
  },

  async verifyPasswordReset(challengeId, answer) {
    return request('/auth/password-reset/verify/', {
      method: 'POST',
      body: { challenge_id: challengeId, answer },
      authenticated: false,
    });
  },

  async completePasswordReset(resetToken, newPassword) {
    return request('/auth/password-reset/confirm/', {
      method: 'POST',
      body: { reset_token: resetToken, new_password: newPassword },
      authenticated: false,
    });
  },

  async logout() {
    try {
      const currentRefreshToken = getRefreshToken();
      if (currentRefreshToken) {
        await request('/auth/logout/', {
          method: 'POST',
          body: () => ({ refresh: getRefreshToken() }),
        });
      }
    } finally {
      clearTokens();
    }
  },
};
