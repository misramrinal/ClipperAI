"""Test project setup and dependencies"""

import sys
import pytest


def test_python_version():
    """Verify Python 3.9+ is being used"""
    assert sys.version_info >= (3, 9), "Python 3.9 or higher required"


def test_all_dependencies_installed():
    """Verify all required packages are available"""
    try:
        import typer
        import rich
        import pydantic
        import yaml
        import google.generativeai
        
        # All imports successful
        assert True
    except ImportError as e:
        pytest.fail(f"Missing dependency: {e}")


def test_project_structure():
    """Verify project structure exists"""
    from pathlib import Path
    
    root = Path(__file__).parent.parent.parent
    
    # Check key directories
    assert (root / "src" / "clipper").exists()
    assert (root / "tests").exists()
    assert (root / "requirements.txt").exists()
    assert (root / "README.md").exists()


def test_package_importable():
    """Verify clipper package can be imported"""
    try:
        import clipper
        assert clipper.__version__ is not None
    except ImportError as e:
        pytest.fail(f"Cannot import clipper package: {e}")
