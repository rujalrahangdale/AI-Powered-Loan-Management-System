import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, test, vi } from 'vitest';
import ApplicationsPage from '../pages/ApplicationsPage';
import NewApplicationPage from '../pages/NewApplicationPage';
import {
  listApplications,
  listApplicants,
  createApplicant,
  createApplication,
} from '../services/api';

const navigateSpy = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateSpy,
  };
});

vi.mock('../services/api', () => ({
  listApplications: vi.fn(),
  listApplicants: vi.fn(),
  createApplicant: vi.fn(),
  createApplication: vi.fn(),
}));

describe('application listing and creation pages', () => {
  beforeEach(() => {
    navigateSpy.mockReset();
  });

  test('applications page renders items and refetches on status filter change', async () => {
    listApplications
      .mockResolvedValueOnce({
        data: {
          items: [
            {
              id: 11,
              loan_type: 'personal',
              amount_requested: 250000,
              tenure_months: 24,
              status: 'submitted',
              submitted_at: '2026-07-20T10:00:00Z',
            },
          ],
          total_count: 1,
        },
      })
      .mockResolvedValueOnce({
        data: {
          items: [
            {
              id: 19,
              loan_type: 'home',
              amount_requested: 6500000,
              tenure_months: 180,
              status: 'approved',
              submitted_at: '2026-07-21T10:00:00Z',
            },
          ],
          total_count: 1,
        },
      });

    render(
      <MemoryRouter>
        <ApplicationsPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/Loan Applications \(1\)/)).toBeInTheDocument();
    });

    expect(screen.getByText('#11')).toBeInTheDocument();

    fireEvent.change(screen.getAllByRole('combobox')[0], { target: { value: 'approved' } });

    await waitFor(() => {
      expect(listApplications).toHaveBeenLastCalledWith({ status: 'approved' });
    });

    expect(screen.getByText('#19')).toBeInTheDocument();
  });

  test('applications page shows empty and error states', async () => {
    listApplications
      .mockResolvedValueOnce({ data: { items: [], total_count: 0 } })
      .mockRejectedValueOnce(new Error('network error'));

    render(
      <MemoryRouter>
        <ApplicationsPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText(/No applications found/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getAllByRole('combobox')[0], { target: { value: 'submitted' } });

    await waitFor(() => {
      expect(screen.getByText('Failed to load applications')).toBeInTheDocument();
    });
  });

  test('new application page creates applicant then submits application', async () => {
    listApplicants.mockResolvedValue({ data: [] });
    createApplicant.mockResolvedValue({ data: { id: 5, name: 'Priya Sharma' } });
    createApplication.mockResolvedValue({ data: { id: 99 } });

    render(
      <MemoryRouter>
        <NewApplicationPage />
      </MemoryRouter>,
    );

    fireEvent.click(screen.getByRole('button', { name: 'Create New Applicant Profile' }));

    fireEvent.change(screen.getByLabelText('Full Name'), { target: { value: 'Priya Sharma' } });
    fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'priya@example.com' } });
    fireEvent.change(screen.getByLabelText('Phone'), { target: { value: '9876543210' } });
    fireEvent.change(screen.getByLabelText('Annual Income (₹)'), { target: { value: '800000' } });
    fireEvent.change(screen.getByLabelText('Credit Score (optional)'), { target: { value: '740' } });
    fireEvent.click(screen.getByRole('button', { name: 'Next →' }));

    await waitFor(() => {
      expect(screen.getByText(/Applicant:/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText('Amount Requested (₹)'), { target: { value: '500000' } });
    fireEvent.change(screen.getByLabelText('Tenure (months)'), { target: { value: '36' } });
    fireEvent.change(screen.getByLabelText('Purpose'), { target: { value: 'Home renovation' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit Application' }));

    await waitFor(() => {
      expect(createApplication).toHaveBeenCalledWith({
        applicant_id: 5,
        loan_type: 'personal',
        amount_requested: 500000,
        tenure_months: 36,
        purpose: 'Home renovation',
      });
    });

    expect(navigateSpy).toHaveBeenCalledWith('/applications/99');
  });

  test('new application page shows validation errors for invalid loan details', async () => {
    listApplicants.mockResolvedValue({
      data: [{ id: 7, name: 'Asha', email: 'asha@example.com' }],
    });

    render(
      <MemoryRouter>
        <NewApplicationPage />
      </MemoryRouter>,
    );

    const applicantSelect = await screen.findByLabelText('Select existing applicant');
    fireEvent.change(applicantSelect, { target: { value: '7' } });

    await waitFor(() => {
      expect(screen.getByText(/Applicant:/)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText('Amount Requested (₹)'), { target: { value: '5000' } });
    fireEvent.change(screen.getByLabelText('Tenure (months)'), { target: { value: '2' } });
    fireEvent.change(screen.getByLabelText('Purpose'), { target: { value: '   ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Submit Application' }));

    expect(screen.getByText(/Amount must be between/)).toBeInTheDocument();
    expect(screen.getByText(/Tenure must be between 6 and 360 months/)).toBeInTheDocument();
    expect(screen.getByText('Purpose is required')).toBeInTheDocument();
    expect(createApplication).not.toHaveBeenCalled();
  });
});
