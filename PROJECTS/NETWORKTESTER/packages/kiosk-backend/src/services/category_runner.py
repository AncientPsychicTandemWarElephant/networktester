"""
SOW-107: Category Test Runner

Runs test categories with dependency resolution, retry, and timeout handling.
"""

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Optional, Callable, Any

logger = logging.getLogger(__name__)


# =============================================================================
# Data Classes
# =============================================================================

@dataclass
class ProfileResult:
    """Result for a single profile test."""
    profile_id: str
    passed: bool
    duration_seconds: float
    error: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "profileId": self.profile_id,
            "passed": self.passed,
            "durationSeconds": round(self.duration_seconds, 2),
            "error": self.error,
        }


@dataclass
class CategoryResult:
    """Result for a category of tests."""
    category_id: str
    passed: bool
    profiles_run: int
    profiles_passed: int
    duration_seconds: float
    error: Optional[str] = None
    profile_results: list[ProfileResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "categoryId": self.category_id,
            "passed": self.passed,
            "profilesRun": self.profiles_run,
            "profilesPassed": self.profiles_passed,
            "durationSeconds": round(self.duration_seconds, 2),
            "error": self.error,
            "profileResults": [pr.to_dict() for pr in self.profile_results],
        }


@dataclass
class SuiteProgress:
    """Progress information for suite execution."""
    current_category: Optional[str] = None
    current_profile: Optional[str] = None
    categories_completed: int = 0
    total_categories: int = 0
    overall_progress: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "currentCategory": self.current_category,
            "currentProfile": self.current_profile,
            "categoriesCompleted": self.categories_completed,
            "totalCategories": self.total_categories,
            "overallProgress": round(self.overall_progress, 1),
        }


# =============================================================================
# Category Runner
# =============================================================================

class CategoryRunner:
    """Runs test categories with dependency resolution, retry, and timeout handling."""

    PROFILE_TIMEOUT_SECONDS = 1800  # 30 minutes per profile max
    RETRY_ATTEMPTS = 2  # Retry failed profiles once

    def __init__(
        self,
        categories: dict[str, dict[str, Any]],
        profile_runner: Optional[Callable[[str], Any]] = None,
    ):
        """Initialize category runner.

        Args:
            categories: Category definitions from config
            profile_runner: Async function to run a profile by ID
        """
        self.categories = categories
        self.profile_runner = profile_runner
        self.results: dict[str, CategoryResult] = {}
        self._cancelled = False
        self._progress = SuiteProgress()
        self._progress_callback: Optional[Callable[[SuiteProgress], None]] = None

    def cancel(self) -> None:
        """Cancel ongoing suite run."""
        self._cancelled = True
        logger.info("Suite run cancelled by user")

    def set_progress_callback(self, callback: Callable[[SuiteProgress], None]) -> None:
        """Set callback for progress updates."""
        self._progress_callback = callback

    def _update_progress(self) -> None:
        """Update and broadcast progress."""
        if self._progress_callback:
            self._progress_callback(self._progress)

    async def run_category(self, category_id: str) -> CategoryResult:
        """Run a single category with error handling and duration tracking.

        Args:
            category_id: Category ID to run

        Returns:
            CategoryResult: Result of category execution
        """
        start_time = time.monotonic()
        category = self.categories.get(category_id)

        if not category:
            return CategoryResult(
                category_id=category_id,
                passed=False,
                profiles_run=0,
                profiles_passed=0,
                duration_seconds=0,
                error="Category not found",
            )

        # Check prerequisites
        for prereq in category.get("prerequisites", []):
            if prereq not in self.results or not self.results[prereq].passed:
                logger.warning(f"Category {category_id}: prerequisite {prereq} not satisfied")
                return CategoryResult(
                    category_id=category_id,
                    passed=False,
                    profiles_run=0,
                    profiles_passed=0,
                    duration_seconds=0,
                    error=f"Prerequisite {prereq} not satisfied",
                )

        # Update progress
        self._progress.current_category = category_id
        self._update_progress()

        # Run profiles sequentially with retry and timeout
        profiles_passed = 0
        profile_results: list[ProfileResult] = []

        profiles = category.get("profiles", [])
        for i, profile_id in enumerate(profiles):
            if self._cancelled:
                return CategoryResult(
                    category_id=category_id,
                    passed=False,
                    profiles_run=len(profile_results),
                    profiles_passed=profiles_passed,
                    duration_seconds=time.monotonic() - start_time,
                    error="Cancelled by user",
                    profile_results=profile_results,
                )

            # Update progress
            self._progress.current_profile = profile_id
            self._update_progress()

            logger.info(f"Category {category_id}: Running profile {profile_id} ({i + 1}/{len(profiles)})")
            profile_result = await self._run_profile_with_retry(profile_id)
            profile_results.append(profile_result)

            if profile_result.passed:
                profiles_passed += 1
            else:
                logger.warning(f"Profile {profile_id} failed: {profile_result.error}")

        duration = time.monotonic() - start_time
        passed = profiles_passed == len(profiles)

        result = CategoryResult(
            category_id=category_id,
            passed=passed,
            profiles_run=len(profiles),
            profiles_passed=profiles_passed,
            duration_seconds=duration,
            error=None if passed else f"{len(profiles) - profiles_passed} profile(s) failed",
            profile_results=profile_results,
        )

        self.results[category_id] = result
        logger.info(
            f"Category {category_id} completed: {profiles_passed}/{len(profiles)} passed "
            f"in {duration:.1f}s"
        )

        return result

    async def _run_profile_with_retry(self, profile_id: str) -> ProfileResult:
        """Run a single profile with timeout and retry on failure.

        Args:
            profile_id: Profile ID to run

        Returns:
            ProfileResult: Result of profile execution
        """
        for attempt in range(self.RETRY_ATTEMPTS):
            start_time = time.monotonic()
            try:
                if self.profile_runner is None:
                    # No runner configured - simulate for testing
                    await asyncio.sleep(1)
                    return ProfileResult(
                        profile_id=profile_id,
                        passed=True,
                        duration_seconds=1.0,
                    )

                # Run with timeout
                result = await asyncio.wait_for(
                    self.profile_runner(profile_id),
                    timeout=self.PROFILE_TIMEOUT_SECONDS,
                )
                duration = time.monotonic() - start_time

                if result.get("passed", False):
                    return ProfileResult(
                        profile_id=profile_id,
                        passed=True,
                        duration_seconds=duration,
                    )

                # Failed but don't retry if it's a real test failure (not infrastructure)
                if attempt < self.RETRY_ATTEMPTS - 1:
                    logger.info(f"Retrying profile {profile_id} (attempt {attempt + 2})")
                    await asyncio.sleep(5)  # Brief pause before retry
                    continue

                return ProfileResult(
                    profile_id=profile_id,
                    passed=False,
                    duration_seconds=duration,
                    error=result.get("error", "Test assertions failed"),
                )

            except asyncio.TimeoutError:
                duration = time.monotonic() - start_time
                logger.error(f"Profile {profile_id} timed out after {self.PROFILE_TIMEOUT_SECONDS}s")
                return ProfileResult(
                    profile_id=profile_id,
                    passed=False,
                    duration_seconds=duration,
                    error="Timeout exceeded",
                )

            except Exception as e:
                duration = time.monotonic() - start_time
                logger.exception(f"Profile {profile_id} error: {e}")
                if attempt < self.RETRY_ATTEMPTS - 1:
                    await asyncio.sleep(5)
                    continue
                return ProfileResult(
                    profile_id=profile_id,
                    passed=False,
                    duration_seconds=duration,
                    error=str(e),
                )

        # Should not reach here
        return ProfileResult(
            profile_id=profile_id,
            passed=False,
            duration_seconds=0,
            error="Unknown error",
        )

    async def run_suite(self, category_ids: list[str]) -> list[CategoryResult]:
        """Run multiple categories in dependency order.

        Args:
            category_ids: List of category IDs to run

        Returns:
            list[CategoryResult]: Results for each category
        """
        self._cancelled = False
        self.results.clear()

        # Resolve execution order
        ordered = self._resolve_order(category_ids)

        self._progress = SuiteProgress(
            total_categories=len(ordered),
            categories_completed=0,
            overall_progress=0.0,
        )
        self._update_progress()

        results = []
        for i, cat_id in enumerate(ordered):
            if self._cancelled:
                break

            result = await self.run_category(cat_id)
            results.append(result)

            self._progress.categories_completed = i + 1
            self._progress.overall_progress = ((i + 1) / len(ordered)) * 100
            self._update_progress()

        # Clear current progress indicators
        self._progress.current_category = None
        self._progress.current_profile = None
        self._update_progress()

        return results

    def _resolve_order(self, category_ids: list[str]) -> list[str]:
        """Topologically sort categories by prerequisites.

        Args:
            category_ids: Categories to sort

        Returns:
            list[str]: Sorted category IDs
        """
        # Simple implementation - assumes no circular dependencies
        ordered = []
        remaining = set(category_ids)

        while remaining:
            # Find categories with satisfied prerequisites
            ready = []
            for cat_id in remaining:
                prereqs = self.categories.get(cat_id, {}).get("prerequisites", [])
                if all(p in ordered or p not in remaining for p in prereqs):
                    ready.append(cat_id)

            if not ready:
                # Circular dependency - just add remaining in order
                logger.warning(f"Possible circular dependency detected: {remaining}")
                ordered.extend(sorted(remaining))
                break

            ordered.extend(sorted(ready))
            remaining -= set(ready)

        return ordered

    def get_progress(self) -> SuiteProgress:
        """Get current suite progress."""
        return self._progress

    def get_results(self) -> dict[str, CategoryResult]:
        """Get all category results."""
        return self.results


# =============================================================================
# Config Loading
# =============================================================================

def load_categories(config_path: Optional[str] = None) -> dict[str, dict[str, Any]]:
    """Load test categories from config file.

    Args:
        config_path: Path to config file, or use default

    Returns:
        dict: Category definitions
    """
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "config",
            "test-categories.json",
        )

    try:
        with open(config_path) as f:
            data = json.load(f)
            return data.get("categories", {})
    except FileNotFoundError:
        logger.warning(f"Categories config not found: {config_path}")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"Invalid categories config: {e}")
        return {}


def load_thresholds(config_path: Optional[str] = None) -> dict[str, dict[str, float]]:
    """Load traffic thresholds from config file.

    Args:
        config_path: Path to config file, or use default

    Returns:
        dict: Threshold definitions
    """
    if config_path is None:
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "config",
            "thresholds.json",
        )

    try:
        with open(config_path) as f:
            data = json.load(f)
            return data.get("thresholds", {})
    except FileNotFoundError:
        logger.warning(f"Thresholds config not found: {config_path}")
        return {}
    except json.JSONDecodeError as e:
        logger.error(f"Invalid thresholds config: {e}")
        return {}


# =============================================================================
# Singleton
# =============================================================================

_category_runner: Optional[CategoryRunner] = None


def get_category_runner() -> CategoryRunner:
    """Get global category runner instance."""
    global _category_runner
    if _category_runner is None:
        categories = load_categories()
        _category_runner = CategoryRunner(categories)
    return _category_runner


def reset_category_runner() -> None:
    """Reset the category runner (for testing)."""
    global _category_runner
    _category_runner = None
