#!/bin/bash

FOLDERS=(
  "component-hierarchy-enhancements"
  "component-hierarchy-system"
  "cross-linking-navigation"
  "database-schema-foundation"
  "fmeastudio-ce-matrix"
  "fmeastudio-initial-design"
  "operational-user-stories"
  "risk-assessment-dashboard"
  "state-based-risk-assessment"
  "system-states-management"
  "test-feature"
  "visualizations-phase-1"
  "visualizations-phase-2"
)

total_scenarios=0
success_count=0
failed_folders=()

echo "═══════════════════════════════════════════════════════"
echo "Test Generation Batch Run - 13 Features"
echo "═══════════════════════════════════════════════════════"
echo

for folder in "${FOLDERS[@]}"; do
  echo -n "Processing $folder... "
  
  output=$(node test-gen.js --input "/home/nicktrevean/dev/active/$folder" 2>&1)
  
  if echo "$output" | grep -q "✅ Test documentation generated successfully"; then
    scenarios=$(echo "$output" | grep "Total Scenarios:" | awk '{print $3}')
    total_scenarios=$((total_scenarios + scenarios))
    success_count=$((success_count + 1))
    echo "✅ $scenarios scenarios"
  else
    failed_folders+=("$folder")
    echo "❌ FAILED"
  fi
done

echo
echo "═══════════════════════════════════════════════════════"
echo "Batch Summary"
echo "═══════════════════════════════════════════════════════"
echo "Successful: $success_count / ${#FOLDERS[@]}"
echo "Total Scenarios Generated: $total_scenarios"
echo
if [ ${#failed_folders[@]} -gt 0 ]; then
  echo "Failed folders:"
  for folder in "${failed_folders[@]}"; do
    echo "  - $folder"
  done
fi
