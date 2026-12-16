import { describe, expect, test } from 'vitest'
import { getApiErrorMessage } from '../utils/apiError'

describe('getApiErrorMessage', () => {
  test('returns detail string as-is', () => {
    const err = { response: { data: { detail: 'Email already registered' } } }
    expect(getApiErrorMessage(err, 'fallback')).toBe('Email already registered')
  })

  test('flattens validation detail array into readable string', () => {
    const err = {
      response: {
        data: {
          detail: [
            { loc: ['body', 'password'], msg: 'Password must be at least 8 characters' },
            { loc: ['body', 'password'], msg: 'Password must contain at least 1 uppercase letter' },
          ],
        },
      },
    }

    expect(getApiErrorMessage(err, 'fallback')).toBe(
      'Password must be at least 8 characters | Password must contain at least 1 uppercase letter',
    )
  })
})
