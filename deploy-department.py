#!/usr/bin/env python3
import argparse
import subprocess
import sys

def main():
    parser = argparse.ArgumentParser(description="Deploy department")
    parser.add_argument('--name', required=True)
    parser.add_argument('--id', required=True)
    parser.add_argument('--env-file')
    args = parser.parse_args()
    
    print(f"Deploying: {args.name} ({args.id})")
    print("Run these commands:")
    print(f"  railway init --name gmail-ai-{args.id}")
    print(f"  railway add --database postgresql")
    print(f"  railway variables --set DEPARTMENT_ID={args.id}")
    print(f"  railway up")

if __name__ == "__main__":
    main()
