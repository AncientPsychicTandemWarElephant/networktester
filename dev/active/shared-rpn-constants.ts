/**
 * RPN (Risk Priority Number) Calculation Constants and Utilities
 *
 * This file should be placed at:
 * /packages/shared/src/constants/rpnCalculations.ts
 *
 * Used by: State-Based Risk Assessment, Component Enhancements, Dashboard, Visualizations
 */

/**
 * RPN Severity Classification Thresholds
 */
export const RPN_THRESHOLDS = {
  CRITICAL: 200,
  HIGH: 100,
  MEDIUM: 40,
} as const;

/**
 * RPN Severity Levels
 */
export enum RPNSeverity {
  CRITICAL = 'Critical',
  HIGH = 'High',
  MEDIUM = 'Medium',
  LOW = 'Low',
}

/**
 * RPN Severity Colors (Tailwind CSS classes)
 */
export const RPN_COLORS = {
  [RPNSeverity.CRITICAL]: '#DC2626', // red-600
  [RPNSeverity.HIGH]: '#EA580C',     // orange-600
  [RPNSeverity.MEDIUM]: '#F59E0B',   // amber-500
  [RPNSeverity.LOW]: '#22C55E',      // green-500
} as const;

/**
 * RPN Severity Background Colors (for badges/cards)
 */
export const RPN_BG_COLORS = {
  [RPNSeverity.CRITICAL]: '#FEE2E2', // red-100
  [RPNSeverity.HIGH]: '#FFEDD5',     // orange-100
  [RPNSeverity.MEDIUM]: '#FEF3C7',   // amber-100
  [RPNSeverity.LOW]: '#D1FAE5',      // green-100
} as const;

/**
 * S/O/D Value Constraints
 */
export const SOD_CONSTRAINTS = {
  MIN: 1,
  MAX: 10,
} as const;

/**
 * Calculate base RPN from S, O, D values
 */
export function calculateBaseRPN(
  severity: number,
  occurrence: number,
  detection: number
): number {
  return severity * occurrence * detection;
}

/**
 * Get RPN severity classification
 */
export function getRPNSeverity(rpn: number): RPNSeverity {
  if (rpn > RPN_THRESHOLDS.CRITICAL) return RPNSeverity.CRITICAL;
  if (rpn >= RPN_THRESHOLDS.HIGH) return RPNSeverity.HIGH;
  if (rpn >= RPN_THRESHOLDS.MEDIUM) return RPNSeverity.MEDIUM;
  return RPNSeverity.LOW;
}

/**
 * Get RPN color (hex code)
 */
export function getRPNColor(rpn: number): string {
  const severity = getRPNSeverity(rpn);
  return RPN_COLORS[severity];
}

/**
 * Get RPN background color (hex code)
 */
export function getRPNBackgroundColor(rpn: number): string {
  const severity = getRPNSeverity(rpn);
  return RPN_BG_COLORS[severity];
}

/**
 * Validate S/O/D value
 */
export function isValidSODValue(value: number): boolean {
  return (
    Number.isInteger(value) &&
    value >= SOD_CONSTRAINTS.MIN &&
    value <= SOD_CONSTRAINTS.MAX
  );
}

/**
 * Format RPN for display
 */
export function formatRPN(rpn: number): string {
  return Math.round(rpn).toString();
}

/**
 * Get severity badge text with icon
 */
export function getSeverityBadge(rpn: number): string {
  const severity = getRPNSeverity(rpn);
  const icons = {
    [RPNSeverity.CRITICAL]: '🔴',
    [RPNSeverity.HIGH]: '🟠',
    [RPNSeverity.MEDIUM]: '🟡',
    [RPNSeverity.LOW]: '🟢',
  };
  return `${icons[severity]} ${severity}`;
}

/**
 * Type Definitions for RPN Calculations
 */

export interface BaseRPNValues {
  baseSeverity: number;
  baseOccurrence: number;
  baseDetection: number;
}

export interface StateRiskOverride {
  id: string;
  stateId: string;
  stateName: string;
  severity: number;
  occurrence: number;
  detection: number;
}

export interface RPNCalculationResult {
  baseRPN: number;
  effectiveRPN: number;
  maxRPN: number;
  maxRPNState: string | null;
  severity: RPNSeverity;
  color: string;
}

/**
 * Calculate RPN with state override support
 *
 * Priority:
 * 1. StateRiskOverride (if exists for given state)
 * 2. ComponentEffect severityOverride (if exists)
 * 3. Base S/O/D values
 */
export function calculateRPNWithOverrides(
  base: BaseRPNValues,
  stateOverrides: StateRiskOverride[],
  targetStateId?: string,
  componentSeverityOverride?: number
): RPNCalculationResult {
  const baseRPN = calculateBaseRPN(
    base.baseSeverity,
    base.baseOccurrence,
    base.baseDetection
  );

  let effectiveRPN = baseRPN;
  let maxRPN = baseRPN;
  let maxRPNState: string | null = null;

  // Check for state-specific override (highest priority)
  if (targetStateId) {
    const stateOverride = stateOverrides.find(
      (override) => override.stateId === targetStateId
    );

    if (stateOverride) {
      effectiveRPN = calculateBaseRPN(
        stateOverride.severity,
        stateOverride.occurrence,
        stateOverride.detection
      );
    } else if (componentSeverityOverride !== undefined) {
      // Component severity override (medium priority)
      effectiveRPN = calculateBaseRPN(
        componentSeverityOverride,
        base.baseOccurrence,
        base.baseDetection
      );
    }
  }

  // Calculate max RPN across all states
  for (const override of stateOverrides) {
    const stateRPN = calculateBaseRPN(
      override.severity,
      override.occurrence,
      override.detection
    );

    if (stateRPN > maxRPN) {
      maxRPN = stateRPN;
      maxRPNState = override.stateName;
    }
  }

  const severity = getRPNSeverity(effectiveRPN);
  const color = getRPNColor(effectiveRPN);

  return {
    baseRPN,
    effectiveRPN,
    maxRPN,
    maxRPNState,
    severity,
    color,
  };
}

/**
 * Example Usage:
 *
 * import { calculateRPNWithOverrides, getRPNSeverity } from '@/constants/rpnCalculations';
 *
 * const failure = {
 *   baseSeverity: 8,
 *   baseOccurrence: 2,
 *   baseDetection: 5,
 * };
 *
 * const stateOverrides = [
 *   { id: '1', stateId: 's1', stateName: 'GRINDING', severity: 10, occurrence: 3, detection: 5 }
 * ];
 *
 * const result = calculateRPNWithOverrides(failure, stateOverrides, 's1');
 * // result.baseRPN = 80
 * // result.effectiveRPN = 150
 * // result.maxRPN = 150
 * // result.maxRPNState = 'GRINDING'
 * // result.severity = 'High'
 */
