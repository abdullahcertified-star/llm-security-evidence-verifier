import os
def launch_tool(user_cmd: str) -> None:
    os.execlp('sh', 'sh', '-c', user_cmd)
