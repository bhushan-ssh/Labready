// The symbol means nobody has to rely on colour alone.
export const CONDITIONS = {
  working: { label: 'Working', symbol: '✓' },
  partial: { label: 'Partly working', symbol: '!' },
  unusable: { label: 'Unusable', symbol: '✕' },
}

export const CATEGORIES = {
  no_power: "Won't turn on",
  no_os: 'Operating system missing',
  no_internet: 'No internet',
  login_failed: 'Password not working',
  missing_software: 'Software missing',
  other: 'Something else',
}

export const STATUSES = {
  reported: 'Reported',
  assigned: 'Assigned',
  in_progress: 'Being fixed',
  fixed: 'Fixed, please check',
  confirmed: 'Confirmed working',
}

export const OPEN_STATUSES = ['reported', 'assigned', 'in_progress']

export function formatDate(value) {
  return new Date(value).toLocaleString('en-IN', { dateStyle: 'medium', timeStyle: 'short' })
}
