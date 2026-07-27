import { describe, expect, it } from 'vitest';
import { addCalendarDays, countInclusiveCalendarDays } from './calendar-range';
import { toLocalDateInputValue } from './local-date';
import { fromLocalDateTimeInputValue, toLocalDateTimeInputValue } from './local-date-time';

describe('toLocalDateInputValue', () => {
  it('uses the local calendar instead of the UTC date', () => {
    const value = new Date(2026, 6, 23, 0, 30);
    expect(toLocalDateInputValue(value)).toBe('2026-07-23');
  });

  it('builds inclusive calendar ranges without a UTC conversion', () => {
    expect(addCalendarDays('2026-07-28', -27)).toBe('2026-07-01');
    expect(countInclusiveCalendarDays('2026-07-01', '2026-07-28')).toBe(28);
  });

  it('round-trips datetime-local values through an API instant', () => {
    const input = '2026-07-24T16:30';
    const instant = fromLocalDateTimeInputValue(input);

    expect(instant).not.toBeNull();
    expect(toLocalDateTimeInputValue(instant)).toBe(input);
  });
});
