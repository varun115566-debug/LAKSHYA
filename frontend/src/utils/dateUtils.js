export function getGreeting(timezone) {
  let hour = new Date().getHours();
  if (timezone) {
    try {
      const formatted = new Intl.DateTimeFormat('en-US', {
        hour: 'numeric',
        hour12: false,
        timeZone: timezone,
      }).format(new Date());
      const parsed = Number.parseInt(formatted, 10);
      if (!Number.isNaN(parsed)) {
        hour = parsed;
      }
    } catch {
      // Fallback to local hour if timezone string is unrecognized
    }
  }
  if (hour < 12) return 'Good morning';
  if (hour < 17) return 'Good afternoon';
  return 'Good evening';
}

export function formatDisplayDate(date = new Date(), timezone) {
  try {
    return new Intl.DateTimeFormat('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
      timeZone: timezone || undefined,
    }).format(date);
  } catch {
    return date.toDateString();
  }
}

export const COMMON_TIMEZONES = [
  'UTC',
  'Asia/Kolkata',
  'Asia/Dubai',
  'Asia/Singapore',
  'Asia/Tokyo',
  'Europe/London',
  'Europe/Paris',
  'Europe/Berlin',
  'America/New_York',
  'America/Chicago',
  'America/Denver',
  'America/Los_Angeles',
  'Australia/Sydney',
];
