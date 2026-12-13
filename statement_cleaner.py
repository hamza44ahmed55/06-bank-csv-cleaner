#!/usr/bin/env python3
"""Entry point: python3 statement_cleaner.py <command> --in statement.csv"""
import sys

from bankcsv.cli import main

if __name__ == "__main__":
    sys.exit(main())
