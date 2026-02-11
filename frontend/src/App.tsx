import { useEffect } from 'react';
import { Login } from './components/Login';
import { Feed } from './components/Feed';
import { useAuthStore } from './store/authStore';

function App() {
  const { isLoggedIn, validateSession } = useAuthStore();

  // Validate session on app load
  useEffect(() => {
    validateSession();
  }, [validateSession]);

  if (!isLoggedIn) {
    return <Login />;
  }

  return <Feed />;
}

export default App;