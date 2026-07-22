import { adaptCrisisStatus } from '../api/adapters/crisisAdapter';
import { adaptRouteCandidate } from '../api/adapters/routeAdapter';
import { adaptShipment } from '../api/adapters/shipmentAdapter';
import { adaptReserveSnapshot } from '../api/adapters/reserveAdapter';
import { adaptReserveOptimizerPlan } from '../api/adapters/reserveOptimizerAdapter';
import { adaptContingencyCandidate } from '../api/adapters/contingencyAdapter';

// Unit Test Suite for Urja Setu API Adapters & Data Contract Layer
export function runAdapterTests() {
  console.log('Running API Adapters & Data Contract Unit Tests...');

  // Test 1: Crisis Adapter Preserves Units & Confidence
  const rawCrisis = {
    id: 'CRISIS-TEST',
    title: 'Test Disruption',
    usable_reserve_days: 42,
    confidence_score: 95,
    affected_volume_unit: 'bpd'
  };
  const adaptedCrisis = adaptCrisisStatus(rawCrisis);
  if (adaptedCrisis.usableReserveDays !== 42) throw new Error('Crisis adapter modified reserve days');
  if (adaptedCrisis.provenance.confidenceScore !== 95) throw new Error('Crisis adapter altered confidence score');
  if (adaptedCrisis.affectedVolumeUnit !== 'bpd') throw new Error('Crisis adapter altered unit');

  // Test 2: Route Adapter Preserves Rejection Reasons and Backend Explanation
  const rawRoute = {
    id: 'ROUTE-TEST',
    name: 'Test Route',
    transit_days: 14,
    confidence_score: 91,
    rejection_reasons: ['Chokepoint Blocked'],
    selection_explanation_backend: 'Optimal cost candidate'
  };
  const adaptedRoute = adaptRouteCandidate(rawRoute);
  if (adaptedRoute.transitDays !== 14) throw new Error('Route adapter modified transit days');
  if (adaptedRoute.rejectionReasons?.[0] !== 'Chokepoint Blocked') throw new Error('Route adapter dropped rejection reason');

  // Test 3: Reserve Optimizer Adapter Does Not Recompute Math
  const rawPlan = {
    plan_version: 'v2.4.1',
    usable_reserve_mbbl: 38.5,
    solver_status: 'optimal',
    todays_optimized_drawdown_mbbl: 0.4
  };
  const adaptedPlan = adaptReserveOptimizerPlan(rawPlan);
  if (adaptedPlan.todaysOptimizedDrawdownMbbl !== 0.4) throw new Error('Optimizer adapter modified drawdown value');
  if (adaptedPlan.solverStatus !== 'optimal') throw new Error('Optimizer adapter modified solver status');

  console.log('All API Adapter Unit Tests Passed Successfully!');
  return true;
}

runAdapterTests();
