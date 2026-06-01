from flask.views import MethodView
from flask_jwt_extended import jwt_required
from flask_smorest import Blueprint

from app.auth_utils import get_current_user
from app.errors import APIError
from app.extensions import db
from app.models import Comment, Post
from app.schemas import CommentCreateSchema, CommentSchema, CommentUpdateSchema

comments_bp = Blueprint(
    "comments", __name__, url_prefix="/api", description="Comment system"
)


def _get_post_or_404(post_id):
    post = db.session.get(Post, post_id)
    if not post:
        raise APIError("Post not found", status_code=404)
    return post


def _get_comment_or_404(comment_id):
    comment = db.session.get(Comment, comment_id)
    if not comment:
        raise APIError("Comment not found", status_code=404)
    return comment


@comments_bp.route("/posts/<int:post_id>/comments")
class PostCommentsView(MethodView):
    @comments_bp.response(200, CommentSchema(many=True))
    def get(self, post_id):
        post = _get_post_or_404(post_id)
        return (
            Comment.query.filter_by(post_id=post.id, parent_id=None)
            .order_by(Comment.created_at.asc())
            .all()
        )

    @jwt_required()
    @comments_bp.arguments(CommentCreateSchema)
    @comments_bp.response(201, CommentSchema)
    def post(self, data, post_id):
        user = get_current_user()
        post = _get_post_or_404(post_id)

        parent_id = data.get("parent_id")
        if parent_id:
            parent = db.session.get(Comment, parent_id)
            if not parent or parent.post_id != post.id:
                raise APIError("Invalid parent comment", status_code=400)

        comment = Comment(
            content=data["content"],
            post_id=post.id,
            author_id=user.id,
            parent_id=parent_id,
        )
        db.session.add(comment)
        db.session.commit()
        return comment


@comments_bp.route("/comments/<int:comment_id>")
class CommentDetailView(MethodView):
    @comments_bp.response(200, CommentSchema)
    def get(self, comment_id):
        return _get_comment_or_404(comment_id)

    @jwt_required()
    @comments_bp.arguments(CommentUpdateSchema)
    @comments_bp.response(200, CommentSchema)
    def put(self, data, comment_id):
        user = get_current_user()
        comment = _get_comment_or_404(comment_id)
        if comment.author_id != user.id:
            raise APIError("Not authorized to update this comment", status_code=403)

        comment.content = data["content"]
        db.session.commit()
        return comment

    @jwt_required()
    @comments_bp.response(204)
    def delete(self, comment_id):
        user = get_current_user()
        comment = _get_comment_or_404(comment_id)
        if comment.author_id != user.id:
            raise APIError("Not authorized to delete this comment", status_code=403)
        db.session.delete(comment)
        db.session.commit()
        return ""
