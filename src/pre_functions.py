import pandas as pd
import requests
import io
from pyignite import Client
import psycopg2

def fetch_clickhouseHTTP(host, database, user, password, port, table, query=None, header=True):
    """
    ClickHouse HTTP tablosundan kolon isimleriyle birlikte veri çeker ve pandas DataFrame olarak döndürür.
    header=False ise kolon isimleri getirilmez, True ise getirilir.
    """
    url = f"http://{host}:{port}/"

    if header:
        col_query = f"SELECT name FROM system.columns WHERE table = '{table}' AND database = '{database}'"
        col_params = {"database": database, "query": col_query}
        try:
            col_response = requests.post(url, params=col_params, timeout=10, auth=(user, password), verify=False)
            col_response.raise_for_status()
            column_names = pd.read_csv(io.StringIO(col_response.text), sep="\t", header=None)[0].tolist()
        except requests.exceptions.RequestException as e:
            print(f"Kolon isimleri alinirken hata oluştu: {e}")
            return None
    else:
        column_names = None

    if query is None:
        query = f"SELECT * FROM {database}.{table} LIMIT 10"
    data_params = {"database": database, "query": query}
    try:
        data_response = requests.post(url, params=data_params, timeout=10, auth=(user, password), verify=False)
        data_response.raise_for_status()
        if header and column_names is not None:
            df = pd.read_csv(io.StringIO(data_response.text), sep="\t", na_values="\\N", header=None, names=column_names)
        else:
            df = pd.read_csv(io.StringIO(data_response.text), sep="\t", na_values="\\N", header=None)
        return df
    except requests.exceptions.RequestException as e:
        print(f"Veri alinirken hata oluştu: {e}")
        return None
    

def fetch_ignite(host, port, user, pwd, table, query=None, header=True):
    """
    Apache Ignite tablosundan kolon isimleriyle birlikte veri çeker ve pandas DataFrame olarak döndürür.
    header=False ise kolon isimleri getirilmez, True ise getirilir.
    """
    url = f"http://{host}:{port}/ignite?cmd=sql"

    if query is None:
        query = f"SELECT * FROM {table} LIMIT 10"

    params = {"sql": query}
    
    try:
        response = requests.get(url, params=params,timeout=60, auth=(user, pwd))
        response.raise_for_status()
        data = response.json()
        
        if header:
            column_names = [col['name'] for col in data['columns']]
            df = pd.DataFrame(data['data'], columns=column_names)
        else:
            df = pd.DataFrame(data['data'])
        
        return df
    except requests.exceptions.RequestException as e:
        print(f"Veri alinirken hata oluştu: {e}")
        return None
    
def fetch_ignite_pyignite(host, port, query):
    """
    PyIgnite ile sorgu sonucunu DataFrame olarak döndürür.
    db_config: {'host': ..., 'port': ...}
    query: SQL sorgusu (str)
    header: True ise kolon isimleri alınır, False ise alınmaz
    """

    ignite = Client()
    ignite.connect(host, port)

    rows = []
    with ignite.sql(query) as cursor:
        for row in cursor:
            rows.append(row)

    if rows:
        df = pd.DataFrame(rows)
    return df

def fetch_datalake(url, port, user, pwd, table, query=None, header=True):

    if query is None:
        query = f"SELECT * FROM {table} LIMIT 10"

    params = {"sql": query}

    try:
        response = requests.get(url, params=params, timeout=60, auth=(user, pwd))
        response.raise_for_status()
        data = response.json()

        if header:
            column_names = [col['name'] for col in data['columns']]
            df = pd.DataFrame(data['data'], columns=column_names)
        else:
            df = pd.DataFrame(data['data'])

        return df
    except requests.exceptions.RequestException as e:
        print(f"Veri alinirken hata oluştu: {e}")
        return None

def fetch_postgresql(host, database, user, password, port, query=None, header=True):
    """
    PostgreSQL tablosundan kolon isimleriyle birlikte veri çeker ve pandas DataFrame olarak döndürür.
    header=False ise kolon isimleri getirilmez, True ise getirilir.
    """
    try:
        conn = psycopg2.connect(
            host=host,
            database=database,
            user=user,
            password=password,
            port=port
        )
        cursor = conn.cursor()

        cursor.execute(query)
        rows = cursor.fetchall()

        if header:
            column_names = [desc[0] for desc in cursor.description]
            df = pd.DataFrame(rows, columns=column_names)
        else:
            df = pd.DataFrame(rows)

        cursor.close()
        conn.close()
        return df
    except Exception as e:
        print(f"Veri alinirken hata oluştu: {e}")
        return None