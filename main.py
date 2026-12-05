from argparse import ArgumentParser
from paramiko import SSHClient, AutoAddPolicy
from pathlib import Path, PurePosixPath
import sys

# uv run .\src\scripts\remote.py -h 192.168.100.166 -u nonetype -p nonetype -c "docker ps"
# ssh nonetype@192.168.100.166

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

def main():
    parser = ArgumentParser(add_help=False)
    parser.add_argument('-h', '--host', required=True)
    parser.add_argument('-u', '--username', required=True)
    parser.add_argument('-p', '--password', required=True)
    parser.add_argument('-c', '--command', required=False)
    parser.add_argument('-uf', '--upload-file', required=False, nargs=2, metavar=('local', 'remote'))
    parser.add_argument('-df', '--download-file', required=False, nargs=2, metavar=('local', 'remote'))

    args = parser.parse_args()
    
    with connect(args.host, args.username, args.password) as client:
        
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