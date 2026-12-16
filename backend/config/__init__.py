import pymysql

# Satisfy Django 5.2's mysqlclient >= 2.2.1 version check when using PyMySQL.
pymysql.version_info = (2, 2, 1, "final", 0)
pymysql.install_as_MySQLdb()
