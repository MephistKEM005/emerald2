from pymongo import MongoClient


class MongoDBClient:
    def __init__(self, connection_string):
        self._client = MongoClient(connection_string)

    def find_document(self, database_name, collection, query, **kwargs):
        return self._client[database_name][collection].find_one(query, **kwargs)

    def delete_document(self, database_name, collection, query):
        self._client[database_name][collection].delete_one(query)

    def add_document(self, database_name, collection, data):
        return self._client[database_name][collection].insert_one(data).inserted_id

    def close(self):
        self._client.close()
