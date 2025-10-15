import os
from flask import Flask, request, jsonify
from azure.cosmos import CosmosClient, PartitionKey, exceptions
from dotenv import load_dotenv
from flask_cors import CORS
from db import init_db_containers
from articles import register_routes as register_article_routes
from directories import register_routes as register_directory_routes
from base import ctx


load_dotenv()
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes
ctx.app = app

init_db_containers(ctx)
register_article_routes(ctx)
register_directory_routes(ctx)

@app.route("/")
def home():
    return jsonify({"message": "Hello from Azure Flask!"})

# Run the server
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
