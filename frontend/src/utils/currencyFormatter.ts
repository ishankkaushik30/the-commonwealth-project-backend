/**
 * The Wealth Project — Currency & Indian Numbering Notation Formatter
 * Parent Legal Entity: J Qube Innovations Private Limited
 * 
 * Formats monetary amounts using authentic Indian comma notation (en-IN):
 * - ₹20,000 (Twenty Thousand)
 * - ₹1,50,000 (One Lakh Fifty Thousand)
 * - ₹12,00,000 (Twelve Lakhs)
 * - ₹1,50,00,000 (One Crore Fifty Lakhs)
 */

export type SupportedLocale = 'en' | 'hi' | 'hinglish';

export interface FormatInrOptions {
  includeSymbol?: boolean;      // Default: true (₹)
  showDecimals?: boolean;       // Default: false for integers, true if fraction exists
  compact?: boolean;            // Compact notation: e.g., ₹1.5L, ₹12Cr
  locale?: SupportedLocale;     // Default: 'en'
}

/**
 * Formats a numeric amount or string into Indian Rupees representation.
 */
export function formatInr(
  amount: number | string | null | undefined,
  options: FormatInrOptions = {}
): string {
  if (amount === null || amount === undefined || isNaN(Number(amount))) {
    return '₹0';
  }

  const num = typeof amount === 'string' ? parseFloat(amount) : amount;
  const {
    includeSymbol = true,
    showDecimals = false,
    compact = false,
    locale = 'en'
  } = options;

  const symbol = includeSymbol ? '₹' : '';
  const sign = num < 0 ? '-' : '';
  const absNum = Math.abs(num);

  if (compact) {
    if (absNum >= 10000000) {
      const cr = (absNum / 10000000).toFixed(2).replace(/\.?0+$/, '');
      const unit = locale === 'hi' ? ' करोड़' : ' Cr';
      return `${sign}${symbol}${cr}${unit}`;
    }
    if (absNum >= 100000) {
      const lakh = (absNum / 100000).toFixed(2).replace(/\.?0+$/, '');
      const unit = locale === 'hi' ? ' लाख' : ' L';
      return `${sign}${symbol}${lakh}${unit}`;
    }
    if (absNum >= 1000) {
      const k = (absNum / 1000).toFixed(1).replace(/\.?0+$/, '');
      const unit = locale === 'hi' ? ' हज़ार' : 'k';
      return `${sign}${symbol}${k}${unit}`;
    }
  }

  // Exact Indian comma grouping
  // Last 3 digits grouped together, preceding digits grouped by 2
  const parts = absNum.toFixed(showDecimals ? 2 : 0).split('.');
  let integerPart = parts[0];
  const decimalPart = parts[1] ? `.${parts[1]}` : '';

  if (integerPart.length > 3) {
    const lastThree = integerPart.substring(integerPart.length - 3);
    const otherNumbers = integerPart.substring(0, integerPart.length - 3);
    const groupedOther = otherNumbers.replace(/\B(?=(\d{2})+(?!\d))/g, ',');
    integerPart = `${groupedOther},${lastThree}`;
  }

  return `${sign}${symbol}${integerPart}${decimalPart}`;
}

/**
 * Parse an INR formatted string back to a numeric float
 */
export function parseInr(formatted: string): number {
  if (!formatted) return 0;
  const clean = formatted.replace(/[₹,\s]/g, '');
  const parsed = parseFloat(clean);
  return isNaN(parsed) ? 0 : parsed;
}
