import sys
import os
sys.path.append(os.getcwd())
from app import get_historical_data
print(get_historical_data('NVDA'))
