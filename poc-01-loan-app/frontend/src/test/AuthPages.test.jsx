import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, test, vi } from 'vitest';
import LoginPage from '../pages/LoginPage';
import RegisterPage from '../pages/RegisterPage';
import { login, register } from '../services/api';

const navigateSpy = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateSpy,
  };
});

vi.mock('../services/api', () => ({
  login: vi.fn(),
  register: vi.fn(),
}));

describe('auth pages', () => {
  beforeEach(() => {
    navigateSpy.mockReset();
  });

  test('login submits credentials, stores token, and navigates', async () => {
    login.mockResolvedValue({ data: { access_token: 'jwt-token-123', role: 'applicant' } });

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'user@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'Secret123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue to Dashboard' }));

    await waitFor(() => {
      expect(login).toHaveBeenCalledWith({ email: 'user@example.com', password: 'Secret123' });
    });

    expect(window.localStorage.setItem).toHaveBeenCalledWith('token', 'jwt-token-123');
    expect(navigateSpy).toHaveBeenCalledWith('/applications');
  });

  test('admin login rejects an applicant account without storing a session', async () => {
    login.mockResolvedValue({ data: { access_token: 'jwt-token-123', role: 'applicant' } });

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Admin' }));
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'user@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'Secret123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue as Admin' }));

    expect(await screen.findByText(/does not have admin access/i)).toBeInTheDocument();
    expect(window.localStorage.setItem).not.toHaveBeenCalledWith('token', 'jwt-token-123');
    expect(navigateSpy).not.toHaveBeenCalled();
  });

  test('admin login accepts a loan officer account', async () => {
    login.mockResolvedValue({ data: { access_token: 'admin-jwt', role: 'loan_officer' } });

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Admin' }));
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'admin@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'Secret123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Continue as Admin' }));

    await waitFor(() => {
      expect(window.localStorage.setItem).toHaveBeenCalledWith('role', 'loan_officer');
    });
    expect(navigateSpy).toHaveBeenCalledWith('/applications');
  });

  test('register shows API error and does not navigate on failure', async () => {
    register.mockRejectedValue({
      response: { data: { detail: 'Email already exists' } },
    });

    render(
      <MemoryRouter>
        <RegisterPage />
      </MemoryRouter>,
    );

    fireEvent.change(screen.getByLabelText('Full Name'), { target: { value: 'Priya Sharma' } });
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'priya@example.com' } });
    fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'Secret123' } });
    fireEvent.click(screen.getByRole('button', { name: 'Register' }));

    await waitFor(() => {
      expect(screen.getByText('Email already exists')).toBeInTheDocument();
    });

    expect(navigateSpy).not.toHaveBeenCalled();
  });
});
