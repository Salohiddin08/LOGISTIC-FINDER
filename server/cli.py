import argparse, os, getpass
from pathlib import Path
from .core import Core, Fault
def main():
    p=argparse.ArgumentParser();p.add_argument('action',choices=['init-admin','migrate']);p.add_argument('--username')
    a=p.parse_args();c=Core(Path(os.environ.get('LF_DB','data/subscriptions.sqlite3')))
    if a.action=='init-admin':
        password=getpass.getpass('Administrator password (12+ characters): ')
        if password!=getpass.getpass('Repeat password: '):raise SystemExit('Passwords do not match.')
        try:c.register({'username':a.username or input('Username: '),'password':password},role='admin')
        except Fault as e:raise SystemExit(e.code)
        print('Administrator created.')
    else:print('Database migrated.')
if __name__=='__main__':main()
