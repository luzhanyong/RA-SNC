"""
Rounding Algorithm Package

加权完成时间问题的舍入算法实现
"""

from .rounding import RoundingScheduler, solve, Rectangle, Group
from .data_loader import DataLoader, SampleDataGenerator, load_problem

__version__ = '1.0.0'
__author__ = 'Open Source Implementation'
__license__ = 'MIT'

__all__ = [
    'RoundingScheduler',
    'solve',
    'Rectangle',
    'Group',
    'DataLoader',
    'SampleDataGenerator',
    'load_problem',
]
