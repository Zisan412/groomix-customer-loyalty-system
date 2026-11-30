import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Navigate, Route, Routes, useNavigate, useParams } from 'react-router-dom';
import AuthPage from './pages/auth/AuthPage.jsx';
import WorkspaceLayout from './layouts/WorkspaceLayout.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import CatalogPage from './pages/CatalogPage.jsx';
import WorkspacePage from './pages/WorkspacePage.jsx';
import { orders as initialOrders, products as initialProducts } from './data/demoData.js';
import { authApi, subscribeToAuthExpiration } from './api/client.js';

const AppContext = createContext(null);
export const useDemo = () => useContext(AppContext);

function toWorkspaceSession(user) {
  if (!user) return null;
  const role = user.role === 'ADMIN' ? 'admin' : 'wholesaler';
  const name = role === 'admin'
    ? [user.first_name, user.last_name].filter(Boolean).join(' ') || user.email
    : user.business_name || [user.first_name, user.last_name].filter(Boolean).join(' ') || user.email;
  return { ...user, role, name };
}

function ProtectedWorkspace() {
  const { session } = useDemo();
  const { role } = useParams();
  if (!session) return <Navigate to="/login" replace />;
  if (role && role !== session.role) return <Navigate to={`/${session.role}/overview`} replace />;
  return <WorkspaceLayout />;
}

function AuthRoute({ mode }) {
  const {
    session,
    login,
    register,
    authNotice,
    authStatus,
    retrySession,
    startPasswordReset,
    verifyPasswordReset,
    completePasswordReset,
  } = useDemo();
  const navigate = useNavigate();
  if (session && mode !== 'forgot') {
    return <Navigate to={`/${session.role}/overview`} replace />;
  }
  const onSignIn = async (credentials, remember) => {
    const user = await login(credentials, remember);
    navigate(`/${user.role}/overview`, { replace: true });
  };
  return <AuthPage
    mode={mode}
    onSignIn={onSignIn}
    onRegister={register}
    onStartPasswordReset={startPasswordReset}
    onVerifyPasswordReset={verifyPasswordReset}
    onCompletePasswordReset={completePasswordReset}
    notice={mode === 'login' ? authNotice : ''}
    onRetrySession={mode === 'login' && authStatus === 'error' ? retrySession : null}
  />;
}

export default function App() {
  const [user, setUser] = useState(null);
  const [authStatus, setAuthStatus] = useState('loading');
  const [authNotice, setAuthNotice] = useState('');
  const [products, setProducts] = useState(initialProducts);
  const [orders, setOrders] = useState(initialOrders);
  const [cart, setCart] = useState([]);
  const [pointsBalance, setPointsBalance] = useState(8450);
  const [toast, setToast] = useState('');
  const session = useMemo(() => toWorkspaceSession(user), [user]);

  const retrySession = useCallback(async () => {
    setAuthStatus('loading');
    setAuthNotice('');
    try {
      const restoredUser = await authApi.restoreSession();
      setUser(restoredUser);
      setAuthStatus(restoredUser ? 'authenticated' : 'anonymous');
    } catch (error) {
      setUser(null);
      setAuthStatus(error.status === 400 || error.status === 401 ? 'anonymous' : 'error');
      setAuthNotice(error.message);
    }
  }, []);

  useEffect(() => {
    const unsubscribe = subscribeToAuthExpiration(() => {
      setUser(null);
      setAuthStatus('anonymous');
      setAuthNotice('Your session has expired. Please sign in again.');
    });
    retrySession();
    return unsubscribe;
  }, [retrySession]);

  const login = async (credentials, remember) => {
    setAuthNotice('');
    const authenticatedUser = await authApi.login(credentials, { remember });
    setUser(authenticatedUser);
    setAuthStatus('authenticated');
    return toWorkspaceSession(authenticatedUser);
  };

  const register = async (registration) => {
    setAuthNotice('');
    return authApi.register(registration);
  };

  const startPasswordReset = (email) => authApi.startPasswordReset(email);
  const verifyPasswordReset = (challengeId, answer) => authApi.verifyPasswordReset(challengeId, answer);
  const completePasswordReset = (resetToken, newPassword) => authApi.completePasswordReset(resetToken, newPassword);

  const signOut = async () => {
    setUser(null);
    setAuthStatus('anonymous');
    setCart([]);
    try {
      await authApi.logout();
      setAuthNotice('');
    } catch (error) {
      setAuthNotice(`You were signed out on this device, but logout could not be fully confirmed. ${error.message}`);
    }
  };

  const notify = (message) => { setToast(message); window.setTimeout(() => setToast(''), 2800); };
  const addToCart = (product, quantity = 1) => {
    setCart((items) => {
      const current = items.find((item) => item.id === product.id);
      return current ? items.map((item) => item.id === product.id ? { ...item, quantity: item.quantity + quantity } : item) : [...items, { ...product, quantity }];
    });
    notify(`${product.name} added to cart`);
  };
  const updateProduct = (product) => {
    setProducts((items) => items.some((item) => item.id === product.id)
      ? items.map((item) => item.id === product.id ? product : item)
      : [{ ...product, id: Math.max(...items.map((item) => item.id)) + 1 }, ...items]);
    notify('Product saved in this demo');
  };
  const placeOrder = ({ payment = 'Advance', amount, pointsUsed = 0 } = {}) => {
    const total = amount ?? cart.reduce((sum, item) => sum + item.price * item.quantity, 0);
    setOrders((items) => [{
      id: `GR-${24100 + items.length}`, wholesaler: session?.name || 'Aarav Wellness Mart',
      date: '24 Nov 2026', amount: total, status: 'Pending approval', payment,
      pointsUsed,
      items: cart.reduce((sum, item) => sum + item.quantity, 0),
    }, ...items]);
    if (pointsUsed > 0) setPointsBalance((balance) => Math.max(0, balance - pointsUsed));
    setCart([]);
    notify('Demo order placed. No payment was processed.');
  };
  const updateOrderStatus = (orderId, status) => {
    const order = orders.find((item) => item.id === orderId);
    setOrders((items) => items.map((item) => item.id === orderId ? { ...item, status } : item));
    if (status === 'Cancelled' && order?.pointsUsed) {
      setPointsBalance((balance) => balance + order.pointsUsed);
    }
  };

  if (authStatus === 'loading') {
    return <main className="auth-loading" role="status">Checking your Groomix session…</main>;
  }

  const value = {
    session,
    login,
    register,
    startPasswordReset,
    verifyPasswordReset,
    completePasswordReset,
    signOut,
    authStatus,
    authNotice,
    retrySession,
    products,
    updateProduct,
    orders,
    updateOrderStatus,
    cart,
    setCart,
    addToCart,
    placeOrder,
    pointsBalance,
    setPointsBalance,
    notify,
  };

  return (
    <AppContext.Provider value={value}>
      <Routes>
        <Route path="/login" element={<AuthRoute mode="login" />} />
        <Route path="/register" element={<AuthRoute mode="register" />} />
        <Route path="/forgot-password" element={<AuthRoute mode="forgot" />} />
        <Route element={<ProtectedWorkspace />}>
          <Route path="/:role/overview" element={<DashboardPage />} />
          <Route path="/:role/products" element={<CatalogPage />} />
          <Route path="/:role/cart" element={<WorkspacePage section="cart" />} />
          <Route path="/:role/:section" element={<WorkspacePage />} />
          <Route path="/" element={<Navigate to={session ? `/${session.role}/overview` : '/login'} replace />} />
        </Route>
        <Route path="*" element={<Navigate to={session ? `/${session.role}/overview` : '/login'} replace />} />
      </Routes>
      {toast && <div className="toast" role="status">{toast}</div>}
    </AppContext.Provider>
  );
}
