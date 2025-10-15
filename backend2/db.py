import os
from azure.cosmos import CosmosClient, PartitionKey, exceptions

def init_db_containers(ctx):
    COSMOS_CONN_STRING = os.getenv("COSMOS_CONNECTION_STRING", "").strip()
    COSMOS_DB_NAME = os.getenv("COSMOS_DB_NAME", "").strip()
    COSMOS_DIR_CONTAINER = os.getenv("COSMOS_DIR_CONTAINER", "").strip()
    COSMOS_ART_CONTAINER = os.getenv("COSMOS_ART_CONTAINER", "").strip()

    if not all([COSMOS_CONN_STRING, COSMOS_DB_NAME, COSMOS_DIR_CONTAINER, COSMOS_ART_CONTAINER]):
        raise RuntimeError("Missing CosmosDB configuration variables in .env")

    try:
        client = CosmosClient.from_connection_string(COSMOS_CONN_STRING)
        database = client.create_database_if_not_exists(id=COSMOS_DB_NAME)

        # Containers
        ctx.directories_container = database.create_container_if_not_exists(
            id=COSMOS_DIR_CONTAINER,
            partition_key=PartitionKey(path="/id"),
            offer_throughput=400
        )

        ctx.articles_container = database.create_container_if_not_exists(
            id=COSMOS_ART_CONTAINER,
            partition_key=PartitionKey(path="/id"),
            offer_throughput=400
        )

        print("Connected to CosmosDB successfully!")

    except exceptions.CosmosHttpResponseError as e:
        print("Failed to connect to CosmosDB:")
        print(e)
        raise
    