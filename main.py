from argparse import ArgumentParser
from paramiko import AuthenticationException, SSHClient, AutoAddPolicy
from pathlib import Path, PurePosixPath
import sys
from getpass import getpass

def connect(host: str, username: str, password: str) -> SSHClient:
    client = SSHClient()
    client.set_missing_host_key_policy(AutoAddPolicy())
    client.connect(host, username=username, password=password)
    return client


def execute_command(client: SSHClient, command: str) -> tuple[str, str, int]:
    _, stdout, stderr = client.exec_command(command)
    return (
        stdout.read().decode(),
        stderr.read().decode(),
        stdout.channel.recv_exit_status()
    )


def upload_file(client: SSHClient, local_path: str | Path, remote_path: str | PurePosixPath) -> None:
    with client.open_sftp() as sftp: sftp.put(str(local_path), str(remote_path))


def download_file(client: SSHClient, remote_path: str | PurePosixPath, local_path: str | Path) -> None:
    with client.open_sftp() as sftp: sftp.get(str(remote_path), str(local_path))


def main() -> None:
    parser = ArgumentParser(add_help=False)
    parser.add_argument('-h', '--host', required=True)
    parser.add_argument('-u', '--username', required=True)
    parser.add_argument('-c', '--command', required=False)
    parser.add_argument('-uf', '--upload-file', required=False, nargs=2, metavar=('local', 'remote'))
    parser.add_argument('-df', '--download-file', required=False, nargs=2, metavar=('local', 'remote'))

    args = parser.parse_args()
    
    password = getpass(f'password for {args.username}: ', echo_char='*')
    
    
    try:
        client = connect(args.host, args.username, password)
    except AuthenticationException:
        print('Password is wrong, please try again', file=sys.stderr)
        sys.exit(1)
    except OSError as e:
        print(f'Could not connect to {args.host}: {e}', file=sys.stderr)
        sys.exit(1)
    
    
    with client:
        
        if args.upload_file:
            local_path, remote_path = args.upload_file
            upload_file(client, local_path, remote_path)
            print(f'{local_path} » {remote_path}')

        if args.download_file:
            local_path, remote_path = args.download_file
            download_file(client, remote_path, local_path)
            print(f'{remote_path} » {local_path}')

        if args.command:
            stdout, stderr, code = execute_command(client, args.command)
            print(stdout, end='')
            print(stderr, end='', file=sys.stderr)
            sys.exit(code)

if __name__ == '__main__':
    main()