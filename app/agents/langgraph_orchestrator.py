import json
from typing import Dict, Any, Optional
from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain.prompts import ChatPromptTemplate

class ExcelDataAnalysisAgent:
    def __init__(self, openai_api_key: str):
        self.llm = ChatOpenAI(
            api_key=openai_api_key,
            model="gpt-3.5-turbo",
            temperature=0
        )
    
    def analyze_question(
        self,
        question: str,
        dataset_info: Dict[str, Any],
        data_sample: str
    ) -> Dict[str, Any]:
        """Analyze user question and generate code to answer it"""
        
        system_prompt = """You are an expert data analyst. Given a user question about an Excel dataset, you need to:
1. Understand the question
2. Generate Python pandas code to answer it
3. Provide a clear explanation of what the code does

The dataset information and sample data are provided below.

Dataset Info: {dataset_info}

Sample Data:
{data_sample}

IMPORTANT RULES:
- Only use pandas operations on the 'df' variable
- Store your final result in a variable called 'analysis_result'
- Don't use external libraries other than pandas and numpy (available as pd and np)
- Focus on answering the specific question asked
- If visualization is needed, describe what chart would be appropriate but don't generate plotting code

Respond with a JSON object containing:
{{
    "understanding": "Your interpretation of the question",
    "code": "Python pandas code to answer the question",
    "explanation": "Clear explanation of what the code does",
    "chart_suggestion": "If applicable, suggest what type of chart would visualize this data"
}}"""
        
        try:
            prompt = ChatPromptTemplate.from_messages([
                ("system", system_prompt),
                ("human", "Question: {question}")
            ])
            
            response = self.llm.invoke(
                prompt.format_messages(
                    dataset_info=json.dumps(dataset_info, indent=2),
                    data_sample=data_sample,
                    question=question
                )
            )
            
            # Try to parse JSON response
            try:
                result = json.loads(response.content)
                return result
            except json.JSONDecodeError:
                # If JSON parsing fails, return the raw response
                return {
                    "understanding": "Failed to parse AI response",
                    "explanation": response.content,
                    "error": "JSON parsing failed"
                }
        
        except Exception as e:
            return {
                "understanding": "Error occurred while processing question",
                "explanation": f"An error occurred: {str(e)}",
                "error": str(e)
            }