import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, test, vi } from 'vitest';
import ApplicationDetailPage from '../pages/ApplicationDetailPage';
import RAGChatbotPage from '../pages/RAGChatbotPage';
import api, { API_BASE, getApplication, updateStatus } from '../services/api';

const navigateSpy = vi.fn();

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateSpy,
    useParams: () => ({ id: '7' }),
  };
});

vi.mock('../services/api', () => ({
  __esModule: true,
  API_BASE: '/api/v1',
  buildAuthHeaders: vi.fn(() => ({ 'Content-Type': 'application/json' })),
  default: { post: vi.fn() },
  getApplication: vi.fn(),
  updateStatus: vi.fn(),
}));

const applicationFixture = {
  id: 7,
  status: 'under_review',
  loan_type: 'home',
  amount_requested: 6000000,
  tenure_months: 180,
  purpose: 'Purchase a flat',
  submitted_at: '2026-07-20T10:00:00Z',
  applicant: {
    name: 'Priya Sharma',
    email: 'priya@example.com',
    phone: '9876543210',
    annual_income: 1200000,
    credit_score: 760,
    employment_status: 'salaried',
  },
  documents: [
    {
      id: 1,
      doc_type: 'income_proof',
      file_name: 'salary-slip.pdf',
      verified: false,
      uploaded_at: '2026-07-20T11:00:00Z',
    },
  ],
  status_history: [
    {
      id: 1,
      old_status: 'submitted',
      new_status: 'under_review',
      changed_by: 'loan.officer@example.com',
      remarks: 'Initial review started',
      changed_at: '2026-07-20T12:00:00Z',
    },
  ],
};

describe('application detail and chatbot pages', () => {
  beforeEach(() => {
    navigateSpy.mockReset();
    global.fetch = vi.fn();
  });

  test('application detail renders data and submits a status update', async () => {
    getApplication
      .mockResolvedValueOnce({ data: applicationFixture })
      .mockResolvedValueOnce({ data: { ...applicationFixture, status: 'approved' } });
    updateStatus.mockResolvedValue({ data: {} });

    render(
      <MemoryRouter>
        <ApplicationDetailPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(screen.getByText('Application #7')).toBeInTheDocument();
    });

    expect(screen.getByText('Loan Details')).toBeInTheDocument();
    expect(screen.getByText('Applicant')).toBeInTheDocument();
    expect(screen.getByText('Documents')).toBeInTheDocument();
    expect(screen.getByText('Status History')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'Update Status' }));
    fireEvent.change(screen.getByLabelText('New Status'), { target: { value: 'approved' } });
    fireEvent.change(screen.getByLabelText('Remarks'), { target: { value: 'Looks good' } });
    fireEvent.click(screen.getByRole('button', { name: 'Update' }));

    await waitFor(() => {
      expect(updateStatus).toHaveBeenCalledWith('7', {
        new_status: 'approved',
        remarks: 'Looks good',
      });
    });

    expect(getApplication).toHaveBeenCalledTimes(2);
  });

  test('chatbot page sends a query and renders bot response with sources', async () => {
    const encoder = new TextEncoder();
    const streamPayload = [
      'data: {"type":"chunk","content":"For a home loan you need income proof and property documents."}\n\n',
      'data: {"type":"sources","sources":["Income proof is mandatory for home loans."]}\n\n',
      'data: {"type":"done"}\n\n',
    ].join('');

    global.fetch.mockResolvedValue({
      ok: true,
      body: new ReadableStream({
        start(controller) {
          controller.enqueue(encoder.encode(streamPayload));
          controller.close();
        },
      }),
    });

    render(<RAGChatbotPage />);

    fireEvent.click(screen.getByRole('button', { name: 'Policy question' }));
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    await waitFor(() => {
      expect(global.fetch).toHaveBeenCalledWith(`${API_BASE}/agent/stream`, expect.objectContaining({
        method: 'POST',
      }));
    });

    expect(screen.getByText(/income proof and property documents/i)).toBeInTheDocument();
    expect(screen.getByText(/Sources \(1\)/)).toBeInTheDocument();
  });

  test('chatbot page shows fallback error message when API request fails', async () => {
    global.fetch.mockRejectedValueOnce(new Error('stream failed'));
    api.post.mockRejectedValueOnce(new Error('request failed'));

    render(<RAGChatbotPage />);

    fireEvent.change(screen.getByPlaceholderText(/Ask about loans/), {
      target: { value: 'How long does approval take?' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Send' }));

    await waitFor(() => {
      expect(screen.getByText(/encountered an error processing your question/i)).toBeInTheDocument();
    });
  });
});
