from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def rank_candidates(resume_text, dataset, jd_text=None):

    # combine dataset skills + certifications
    candidate_profiles = (
        dataset["Skills"].astype(str) + " " +
        dataset.get("Certifications", "").astype(str)
    ).tolist()

    # combine resume + JD (safe)
    combined_text = resume_text + " " + (jd_text or "")

    documents = candidate_profiles + [combined_text]

    vectorizer = TfidfVectorizer()

    tfidf_matrix = vectorizer.fit_transform(documents)

    similarity_scores = cosine_similarity(
        tfidf_matrix[-1], tfidf_matrix[:-1]
    )

    dataset["Similarity Score"] = similarity_scores[0]

    ranked = dataset.sort_values(
        by="Similarity Score",
        ascending=False
    )

    return ranked