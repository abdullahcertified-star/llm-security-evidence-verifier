import ftplib
import ssl

def connect_secure_ftp(host: str) -> ftplib.FTP_TLS:
    client = ftplib.FTP_TLS(host, context=ssl.create_default_context())
    return client
