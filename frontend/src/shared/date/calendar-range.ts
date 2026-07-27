import { toLocalDateInputValue } from './local-date';

function parseCalendarDate(value: string): [number, number, number] {
  const parts = value.split('-').map(Number);
  const [year, month, day] = parts;
  if (
    parts.length !== 3 ||
    parts.some((part) => !Number.isInteger(part)) ||
    year === undefined ||
    month === undefined ||
    day === undefined ||
    month < 1 ||
    month > 12 ||
    day < 1 ||
    day > 31
  ) {
    throw new RangeError(`Invalid calendar date: ${value}`);
  }
  return [year, month, day];
}

export function addCalendarDays(value: string, amount: number): string {
  const [year, month, day] = parseCalendarDate(value);
  const date = new Date(year, month - 1, day);
  date.setDate(date.getDate() + amount);
  return toLocalDateInputValue(date);
}

export function countInclusiveCalendarDays(start: string, end: string): number {
  const [startYear, startMonth, startDay] = parseCalendarDate(start);
  const [endYear, endMonth, endDay] = parseCalendarDate(end);
  const milliseconds =
    Date.UTC(endYear, endMonth - 1, endDay) - Date.UTC(startYear, startMonth - 1, startDay);
  return milliseconds / 86_400_000 + 1;
}
