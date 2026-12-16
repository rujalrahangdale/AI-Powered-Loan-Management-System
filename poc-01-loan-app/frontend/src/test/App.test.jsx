import { fireEvent, render, screen } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import App from '../App';

vi.mock('../pages/LoginPage', () => ({
  default: () => <div>Login Page</div>,
}));

vi.mock('../pages/RegisterPage', () => ({
  default: () => <div>Register Page</div>,
}));

vi.mock('../pages/ApplicationsPage', () => ({
  default: () => <div>Applications Page</div>,
}));

vi.mock('../pages/ApplicationDetailPage', () => ({
  default: () => <div>Application Detail Page</div>,
}));

vi.mock('../pages/NewApplicationPage', () => ({
  default: () => <div>New Application Page</div>,
}));

vi.mock('../pages/DashboardPage', () => ({
  default: () => <div>Dashboard Page</div>,
}));

vi.mock('../pages/RAGChatbotPage', () => ({
  default: () => <div>RAG Chatbot Page</div>,
}));

describe('App routing and guards', () => {
  test('shows login page without token', () => {
    window.localStorage.getItem.mockImplementation(() => null);
    window.history.pushState({}, '', '/applications');

    render(<App />);

    expect(screen.getByText('Login Page')).toBeInTheDocument();
    expect(screen.queryByText('Applications Page')).not.toBeInTheDocument();
  });

  test('shows protected application route with token', () => {
    window.localStorage.getItem.mockImplementation((key) =>
      key === 'token' ? 'fake-jwt-token' : null,
    );
    window.history.pushState({}, '', '/applications');

    render(<App />);

    expect(screen.getByText('Applications Page')).toBeInTheDocument();
    expect(screen.getByText(/loan app/i)).toBeInTheDocument();
  });

  test('redirects applicants away from admin-only routes', () => {
    window.localStorage.getItem.mockImplementation((key) => {
      if (key === 'token') return 'fake-jwt-token';
      if (key === 'role') return 'applicant';
      return null;
    });
    window.history.pushState({}, '', '/dashboard');

    render(<App />);

    expect(screen.getByText('Applications Page')).toBeInTheDocument();
    expect(screen.queryByText('Dashboard Page')).not.toBeInTheDocument();
  });

  test('logout removes token and returns to login page', () => {
    let token = 'fake-jwt-token';

    window.localStorage.getItem.mockImplementation((key) =>
      key === 'token' ? token : null,
    );
    window.localStorage.removeItem.mockImplementation(() => {
      token = null;
    });
    window.history.pushState({}, '', '/applications');

    render(<App />);

    fireEvent.click(screen.getByRole('button', { name: 'Logout' }));

    expect(window.localStorage.removeItem).toHaveBeenCalledWith('token');
    expect(screen.getByText('Login Page')).toBeInTheDocument();
  });
});
