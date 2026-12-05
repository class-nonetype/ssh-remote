from argparse import ArgumentParser
from paramiko import AuthenticationException, BadHostKeyException, SSHClient, AutoAddPolicy
from pathlib import Path, PurePosixPath
from getpass import getpass

import sys


def size(n: float) -> str:
    for unit in ('B', 'KB', 'MB', 'GB'):
        if n < 1024: return f'{n:.1f} {unit}'
        n /= 1024
    return f'{n:.1f} TB'


def connect(host: str, username: str, password: str) -> SSHClient:
    client = SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(AutoAddPolicy())
    client.connect(host, username=username, password=password)
    return client


def execute_command(client: SSHClient, command: str, sudo_password: str | None = None) -> tuple[str, str, int]:
    stdin, stdout, stderr = client.exec_command(command)
    if sudo_password:
        stdin.write(sudo_password + '\n')
        stdin.flush()

    return (
        stdout.read().decode(),
        stderr.read().decode(),
        stdout.channel.recv_exit_status()
    )


def upload_file(client: SSHClient, local_path: str | Path, remote_path: str | PurePosixPath) -> int:
    with client.open_sftp() as sftp: return sftp.put(str(local_path), str(remote_path)).st_size


def download_file(client: SSHClient, remote_path: str | PurePosixPath, local_path: str | Path) -> int:
    with client.open_sftp() as sftp: sftp.get(str(remote_path), str(local_path))
    return Path(local_path).stat().st_size


def main() -> None:
    parser = ArgumentParser(add_help=False)
    parser.add_argument('-h', '--host', required=True)
    parser.add_argument('-u', '--username', required=True)
    parser.add_argument('-c', '--command', required=False)
    parser.add_argument('-uf', '--upload-file', required=False, nargs=2, metavar=('local', 'remote'))
    parser.add_argument('-df', '--download-file', required=False, nargs=2, metavar=('local', 'remote'))

    args = parser.parse_args()
    if not (args.command or args.upload_file or args.download_file):
        parser.error('use -c, -uf or -df')
    
    password = getpass(f'Password for {args.username}: ', echo_char='*')
    
    
    try:
        client = connect(args.host, args.username, password)
    
    except AuthenticationException:
        print('Password is wrong, please try again', file=sys.stderr)
        sys.exit(1)

    except OSError as e:
        print(f'Could not connect to {args.host}: {e}', file=sys.stderr)
        sys.exit(1)
    
    except BadHostKeyException:
        print(f'Host key for {args.host} changed. Check ~/.ssh/known_hosts', file=sys.stderr)
        sys.exit(1)

    
    with client:
        
        if args.upload_file:
            local_path, remote_path = args.upload_file
            n = upload_file(client, local_path, remote_path)
            print(f"'{local_path}' » '{remote_path}' ({size(n)})")

        if args.download_file:
            local_path, remote_path = args.download_file
            n = download_file(client, remote_path, local_path)
            print(f"'{remote_path}' » '{local_path}' ({size(n)})")

        if args.command:
            command = args.command
            use_sudo = command.startswith('sudo')
            if use_sudo and ' -S' not in command:
                command = 'sudo -S -p \'\' ' + command.removeprefix('sudo ')
            
            stdout, stderr, code = execute_command(client, command, password if use_sudo else None)
            print(stdout, end='')
            print(stderr, end='', file=sys.stderr)
            sys.exit(code)

if __name__ == '__main__':
    main()