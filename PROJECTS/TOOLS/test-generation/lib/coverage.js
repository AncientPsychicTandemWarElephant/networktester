/**
 * coverage.js - Generate coverage matrix from requirements and scenarios
 */

/**
 * Generate coverage matrix
 * @param {object} requirements - Extracted requirements
 * @param {Array} scenarios - Generated test scenarios
 * @returns {object} Coverage matrix object
 */
export function generateCoverageMatrix(requirements, scenarios) {
  const features = mapFeaturesToScenarios(requirements.features, scenarios);
  const byPriority = calculatePriorityDistribution(scenarios);
  const gaps = identifyCoverageGaps(requirements, scenarios);
  const totalCoverage = calculateTotalCoverage(features);

  return {
    features,
    byPriority,
    gaps,
    totalCoverage,
  };
}

/**
 * Map features to their test scenarios
 */
function mapFeaturesToScenarios(features, scenarios) {
  return features.map((feature, index) => {
    // Find scenarios that map to this feature
    // Simple heuristic: scenarios are grouped by index
    const scenariosPerFeature = Math.ceil(scenarios.length / Math.max(features.length, 1));
    const startIdx = index * scenariosPerFeature;
    const endIdx = Math.min(startIdx + scenariosPerFeature, scenarios.length);

    const featureScenarios = scenarios.slice(startIdx, endIdx);

    return {
      id: feature.id,
      name: feature.name,
      description: feature.description,
      scenarios: featureScenarios.map(s => s.id),
      coverage: 0, // Initially 0%, will be updated as tests are implemented
      status: '❌ Not Covered',
    };
  });
}

/**
 * Calculate test distribution by priority
 */
function calculatePriorityDistribution(scenarios) {
  const distribution = {
    P0: { total: 0, covered: 0, percentage: 0 },
    P1: { total: 0, covered: 0, percentage: 0 },
    P2: { total: 0, covered: 0, percentage: 0 },
    P3: { total: 0, covered: 0, percentage: 0 },
  };

  scenarios.forEach(scenario => {
    const priority = scenario.priority;
    if (distribution[priority]) {
      distribution[priority].total++;
      // Initially covered = 0, will be updated as tests are implemented
    }
  });

  // Calculate percentages
  Object.keys(distribution).forEach(priority => {
    const { total, covered } = distribution[priority];
    distribution[priority].percentage = total > 0 ? Math.round((covered / total) * 100) : 0;
  });

  return distribution;
}

/**
 * Identify coverage gaps
 */
function identifyCoverageGaps(requirements, scenarios) {
  const gaps = [];

  // Gap 1: Success criteria not covered by scenarios
  requirements.successCriteria.forEach(criterion => {
    const covered = scenarios.some(s =>
      s.title.toLowerCase().includes(criterion.toLowerCase().substring(0, 20))
    );

    if (!covered) {
      gaps.push(`Success criterion not tested: "${criterion}"`);
    }
  });

  // Gap 2: Features without scenarios
  requirements.features.forEach(feature => {
    const covered = scenarios.some(s =>
      s.title.toLowerCase().includes(feature.name.toLowerCase())
    );

    if (!covered) {
      gaps.push(`Feature not tested: "${feature.name}"`);
    }
  });

  // Limit to top 10 gaps
  return gaps.slice(0, 10);
}

/**
 * Calculate total coverage percentage
 */
function calculateTotalCoverage(features) {
  if (features.length === 0) return 0;

  const totalCoverage = features.reduce((sum, f) => sum + f.coverage, 0);
  return Math.round(totalCoverage / features.length);
}
