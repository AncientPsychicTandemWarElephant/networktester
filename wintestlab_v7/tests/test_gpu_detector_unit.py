"""Unit tests exercising GPU detector hardware fallbacks (coverage uplift)."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import builtins
import os

import pytest

from wintestlab_v7.core import gpu_detector as gpu_detector_module
from wintestlab_v7.core.gpu_detector import GPUDetector


@pytest.mark.asyncio
async def test_detect_gpu_support_env_override(monkeypatch):
    monkeypatch.setenv("WINTESTLAB_GPU_VENDOR", "nvidia")
    monkeypatch.setenv("WINTESTLAB_GPU_VRAM_MB", "4096")
    monkeypatch.setenv("WINTESTLAB_GPU_DRIVER", "555.55")
    monkeypatch.setattr(gpu_detector_module.platform, "system", lambda: "Windows")

    detector = GPUDetector()
    info = await detector.detect_gpu_support()

    assert info.vendor == "nvidia"
    assert info.driver_version == "555.55"
    assert info.hardware_acceleration is True
    assert info.direct3d_support is True


def _fake_completed(stdout: str, returncode: int = 0):
    return SimpleNamespace(stdout=stdout, returncode=returncode)


def test_detect_vendor_linux_lspci(monkeypatch):
    detector = GPUDetector()
    monkeypatch.setattr(gpu_detector_module.platform, "system", lambda: "Linux")
    monkeypatch.setattr(gpu_detector_module.subprocess, "run", lambda *a, **k: _fake_completed("01:00.0 VGA controller: NVIDIA Corporation GeForce"))

    vendor = detector._detect_vendor()
    assert vendor == "nvidia"


def test_detect_linux_vram_hw_nvidia_smi(monkeypatch):
    detector = GPUDetector()
    monkeypatch.setattr(gpu_detector_module.subprocess, "run", lambda *a, **k: _fake_completed("4096"))

    assert detector._detect_linux_vram_hw() == 4096


def test_detect_linux_vram_hw_sysfs(monkeypatch, tmp_path):
    detector = GPUDetector()

    fake_file = tmp_path / "mem_info_vram_total"
    fake_file.write_text(str(8 * 1024 * 1024 * 1024))  # 8 GiB

    def fake_exists(path: str) -> bool:
        return path == "/sys/class/drm/card0/device/mem_info_vram_total"

    def fake_open(path: str, mode: str = "r", *args, **kwargs):
        if path == "/sys/class/drm/card0/device/mem_info_vram_total":
            return fake_file.open(mode)
        return builtins.open(path, mode, *args, **kwargs)

    monkeypatch.setattr(gpu_detector_module.os.path, "exists", fake_exists)
    monkeypatch.setattr(gpu_detector_module, "open", fake_open, raising=False)
    monkeypatch.setattr(gpu_detector_module.subprocess, "run", lambda *a, **k: _fake_completed("", returncode=1))

    assert detector._detect_linux_vram_hw() == 8192


def test_recommended_settings_profiles():
    detector = GPUDetector()

    high = detector.get_recommended_settings(SimpleNamespace(has_gpu=True, vram_mb=4096))
    medium = detector.get_recommended_settings(SimpleNamespace(has_gpu=True, vram_mb=512))
    low = detector.get_recommended_settings(SimpleNamespace(has_gpu=False, vram_mb=0))

    assert high["profile"] == "high" and high["use_gpu"] is True
    assert medium["profile"] == "medium"
    assert low["use_gpu"] is False and low["profile"] == "low"
