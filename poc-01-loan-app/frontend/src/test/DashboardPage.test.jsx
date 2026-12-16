import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, test, vi } from 'vitest';
import DashboardPage from '../pages/DashboardPage';
import { getDashboardSummary } from '../services/api';

vi.mock('../services/api', () => ({
  getDashboardSummary: vi.fn(),
}));

describe('DashboardPage', () => {
  test('renders dashboard summary cards and tables', async () => {
    getDashboardSummary.mockResolvedValue({
      data: {
        total_applications: 12,
        total_amount_requested: 1500000,
        by_status: {
          submitted: 3,
          approved: 7,
          rejected: 2,
        },
        by_loan_type: {
          personal: 5,
          home: 4,
          auto: 3,
        },
      },
    });

    render(<DashboardPage />);

    await waitFor(() => {
      expect(screen.getByText('Dashboard')).toBeInTheDocument();
    });

    expect(screen.getByText('Total Applications')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('Applications by Status')).toBeInTheDocument();
    expect(screen.getByText('Applications by Loan Type')).toBeInTheDocument();
  });

  test('renders error banner when API fails', async () => {
    getDashboardSummary.mockRejectedValue({
      response: { data: { detail: 'Failed to load dashboard data' } },
    });

    render(<DashboardPage />);

    await waitFor(() => {
      expect(screen.getByText('Failed to load dashboard data')).toBeInTheDocument();
    });
  });
});
