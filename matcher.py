from sentence_transformers import SentenceTransformer ,util

model = SentenceTransformer('all-MiniLM-L6-v2')

def calculate_similarity(resume_text,job_description):
    resume_embedding = model.encode(resume_text,convert_to_tensor=True)
    job_embedding = model.encode(job_description,convert_to_tensor=True)
    similarity = util.pytorch_cos_sim(resume_embedding,job_embedding)
    return round(float(similarity[0][0])*100,2)
