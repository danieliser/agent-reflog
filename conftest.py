"""Root conftest — ensures the project root is on sys.path for test discovery."""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
