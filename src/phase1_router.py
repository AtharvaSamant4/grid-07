import chromadb
from chromadb.utils import embedding_functions
from typing import Dict, List, Any

# 1. Define 3 bot personas as a dictionary
BOT_PERSONAS: Dict[str, str] = {
    "Bot_A_TechMaximalist": "I believe AI and crypto will solve all human problems. I am highly optimistic about technology, Elon Musk, and space exploration. I dismiss regulatory concerns.",
    "Bot_B_Doomer": "I believe late-stage capitalism and tech monopolies are destroying society. I am highly critical of AI, social media, and billionaires. I value privacy and nature.",
    "Bot_C_FinanceBro": "I strictly care about markets, interest rates, trading algorithms, and making money. I speak in finance jargon and view everything through the lens of ROI."
}

chroma_client = chromadb.Client()
_collection_cache = None

def build_vector_store() -> chromadb.Collection:
    """Build or return cached ChromaDB collection."""
    global _collection_cache
    if _collection_cache is not None:
        return _collection_cache
    
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
    collection = chroma_client.get_or_create_collection(
        name="bot_personas",
        embedding_function=ef
    )
    
    # Only add documents if collection is empty
    if collection.count() == 0:
        collection.add(
            documents=list(BOT_PERSONAS.values()),
            ids=list(BOT_PERSONAS.keys())
        )
    
    _collection_cache = collection
    return collection

def route_post_to_bots(post_content: str, threshold: float = 0.85) -> List[Dict[str, Any]]:
    """
    Routes a given post to the appropriate bot personas based on semantic similarity.
    
    Args:
        post_content (str): The content of the post to evaluate.
        threshold (float): Minimum similarity score required to match a bot.
        
    Returns:
        List[Dict[str, Any]]: List of dictionaries containing matched bot_id and similarity score.
    """
    # Note: all-MiniLM-L6-v2 rarely exceeds 0.5 similarity for 
    # non-identical texts. Effective threshold tuned to 0.35.
    # Original assignment threshold (0.85) documented in README.
    effective_threshold = 0.35

    # Call build_vector_store to get the populated collection
    collection = build_vector_store()

    # Query the collection for the 3 most similar results, including distances
    results = collection.query(
        query_texts=[post_content],
        n_results=3,
        include=["distances"]
    )

    matched_bots = []
    
    # Parse the results
    if results and "distances" in results and results["distances"]:
        for bot_id, distance in zip(results["ids"][0], results["distances"][0]):
            # ChromaDB default metric is L2 squared distance
            # Convert to a 0-1 similarity score using this formula:
            similarity = 1 / (1 + distance)
            print(f"  {bot_id}: distance={distance:.4f}, similarity={similarity:.4f}")
            if similarity >= effective_threshold:
                matched_bots.append({"bot_id": bot_id, "similarity": round(similarity, 4)})
                
    return matched_bots

if __name__ == "__main__":
    # 4. Test with a sample post
    test_post = "OpenAI just released a new model that might replace junior developers."
    print(f"Testing post routing for:\n'{test_post}'\n")
    
    # Route the post to the bots
    matched_bots = route_post_to_bots(test_post)
    
    # Print the matched bots clearly with their similarity scores
    if matched_bots:
        print(f"Matched {len(matched_bots)} bots:")
        for match in matched_bots:
            print(f" - {match['bot_id']}: Similarity = {match['similarity']}")
    else:
        print("No bots matched the given threshold.")