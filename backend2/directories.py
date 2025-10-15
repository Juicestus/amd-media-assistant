from flask import Flask, request, jsonify
from azure.cosmos import CosmosClient, PartitionKey, exceptions

def register_routes(ctx):

    @ctx.app.route("/api/getArticleDirectories", methods=["GET"])
    def get_directories():
        try:
            items = list(ctx.directories_container.read_all_items())
            return jsonify(items)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
        
    @ctx.app.route("/api/deleteArticleDirectory", methods=["DELETE"])
    def delete_directory():
        try:
            directory_id = request.args.get("id")
            if not directory_id:
                return jsonify({"error": "Directory ID is required"}), 400
            
            # Assuming the directory's partition key is the same as its ID
            # If it's different, adjust the partition_key value accordingly
            ctx.directories_container.delete_item(item=directory_id, partition_key=directory_id)
            
            return jsonify({"message": f"Directory with ID {directory_id} deleted successfully"})
        except exceptions.CosmosResourceNotFoundError:
            return jsonify({"error": f"Directory with ID {directory_id} not found"}), 404
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @ctx.app.route("/api/addArticleDirectory", methods=["POST"])
    def add_directory():
        try:
            data = request.get_json()
            
            if not data or 'id' not in data or 'url' not in data:
                return jsonify({"error": "Please provide both id and url in the request body."}), 400
            
            # Create the new directory item
            directory_item = {
                'id': data['id'],
                'url': data['url']
            }
            
            # Create item in the container
            ctx.directories_container.create_item(body=directory_item)
            
            return jsonify({"message": f"Added Article Directory {data['id']} with URL {data['url']}"}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500