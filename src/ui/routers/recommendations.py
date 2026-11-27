from fastapi import APIRouter
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.agents.schemas import UserRequest, Response, ClarifyingQuestion, RecommendationResponse, RecommendationItem

router = APIRouter(prefix="/api/v1", tags=["recommendations"])

"""
Currently, we only return mock responses

TODO: Change to actual responses
"""
@router.post(
    "/chat/", 
    response_model=Response
)
async def chat(req: UserRequest) -> Response:
    message = req.message.strip()

    if not message:
        raise StarletteHTTPException(422)

    if "clarify1" in message:
        return Response(
            mode="clarify",
            content=ClarifyingQuestion(
                question="Which genre do like the most?",
                options=["Action", "Comedy", "Drama", "Sci-Fi", "Romance", "Horror"]
            )
        )

    if "clarify2" in message:
        return Response(
            mode="clarify",
            content=ClarifyingQuestion(
                question="What kind of movies are you in the mood for?",
                options=[]
            )
        )

    return Response(
        mode="recommend",
        content=RecommendationResponse(
            recommendations=[
                RecommendationItem(
                    item_id="1198",
                    title="Raiders of the Lost Ark (1981)",
                    description="Action/Adventure. Archaeologist Indiana Jones races Nazi forces to find the " \
                                "legendary Ark of the Covenant.",
                    explanation="You said you enjoy fast-paced adventure movies with a classic feel, and this " \
                                "matches both your stated genre preference (Adventure) and your interest in films " \
                                "from the 1980s. It's also one of the highest-rated titles in the Action/Adventure " \
                                "genre in our dataset."
                ),
                RecommendationItem(
                    item_id="2571",
                    title="Matrix, The (1999)",
                    description="Action/Sci-Fi. A computer hacker learns the true nature of his reality and his " \
                                "role in the war against its controllers.",
                    explanation="Based on your interest in Sci-Fi and Action, this title was selected because it " \
                                "shares both genres with your stated preferences and has strong overlap with other " \
                                "users in the dataset who rated similarly to you."
                ),
                RecommendationItem(
                    item_id="2959",
                    title="Fight Club (1999)",
                    description="Drama/Thriller. An insomniac office worker forms an underground fight club that " \
                                "spirals into something much larger.",
                    explanation="You mentioned wanting something more intense and thought-provoking; this film " \
                                "matches your mood preference (intense) and is frequently co-rated highly by users " \
                                "who also liked 'The Matrix', which you listed as a favorite."
                )
            ],
            summary="Based on your preference for Action and Sci-Fi movies with an intense tone, here are three " \
                    "picks from the dataset that match your stated interests and align with similar users' ratings.",
        )
    )
        