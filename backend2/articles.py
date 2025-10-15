from flask import Flask, request, jsonify
from azure.cosmos import CosmosClient, PartitionKey, exceptions
import os
import random
from hashlib import sha1

def register_routes(ctx):
    
    @ctx.app.route("/api/getAllArticles", methods=["GET"])
    def get_articles():
        try:
            items = list(ctx.articles_container.read_all_items())
            return jsonify(items)
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @ctx.app.route("/api/getAllArticlesPreview", methods=["GET"])
    def get_all_articles_preview():
        try:
            query = "SELECT c.id, c.title, c.category, c.url, c.site, c.timestamp, c.key FROM c"
            items = list(ctx.articles_container.query_items(
                query=query,
                enable_cross_partition_query=True
            ))
            
            # Add empty content field to each article
            articles_with_content = [{**item, "content": ""} for item in items]
            
            return jsonify(articles_with_content)
        except Exception as e:
            return jsonify({"error": "Couldn't fetch articles from database."}), 500
    
    @ctx.app.route("/api/getArticleById", methods=["GET"])
    def get_article_by_id():
        article_id = request.args.get('id')
        if not article_id:
            return jsonify({"error": "Article ID is required"}), 400
        
        try:
            query = "SELECT * FROM c WHERE c.id = @id"
            params = [{"name": "@id", "value": article_id}]
            items = list(ctx.articles_container.query_items(
                query=query,
                parameters=params,
                enable_cross_partition_query=True
            ))
            
            if items and len(items) > 0:
                return jsonify(items[0])
            else:
                return jsonify({"error": "Article not found"}), 404
        except Exception as e:
            return jsonify({"error": str(e)}), 500
    
    @ctx.app.route("/api/getArticlesPreviewByCategory", methods=["GET"])
    def get_articles_preview_by_category():
        category = request.args.get('category')
        if not category:
            return jsonify({"error": "Category is required"}), 400
        
        if category not in ARTICLE_CATEGORIES:
            return jsonify({"error": "Invalid category"}), 400
        
        try:
            query = "SELECT c.id, c.title, c.category, c.url, c.site, c.timestamp, c.key FROM c WHERE c.category = @category"
            params = [{"name": "@category", "value": category}]
            items = list(ctx.articles_container.query_items(
                query=query,
                parameters=params,
                enable_cross_partition_query=True
            ))
            
            # Filter items with title and add empty content
            filtered_items = [item for item in items if item.get("title", "")]
            articles_with_content = [{**item, "content": ""} for item in filtered_items]
            
            # Shuffle the articles
            random.shuffle(articles_with_content)
            
            return jsonify(articles_with_content)
        except Exception as e:
            return jsonify({"error": "Articles not found"}), 404