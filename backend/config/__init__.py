# Let Django use PyMySQL, a pure-Python driver, for its MySQL connection.
import pymysql

pymysql.install_as_MySQLdb()
