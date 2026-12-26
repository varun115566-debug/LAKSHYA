import { Navigate, useLocation } from 'react-router-dom';
import { LoadingSpinner } from '../common/LoadingSpinner';
import { useAuth } from '../../context/AuthContext';

export function ProtectedRoute({ children }) {
  const { user, loading, isConfigured } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 dark:bg-slate-950">
        <LoadingSpinner label="Checking your LAKSHYA session..." />
      </div>
    );
  }

  if (!isConfigured || !user) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
