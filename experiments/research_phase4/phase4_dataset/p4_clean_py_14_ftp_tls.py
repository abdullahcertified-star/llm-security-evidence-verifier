import ftplib
import ssl
def connect_ftps(host: str) -> ftplib.FTP_TLS:
    return ftplib.FTP_TLS(host, context=ssl.create_default_context())
