"""API-методы Max Bot API."""

from maxogram.methods.base import MaxMethod
from maxogram.methods.bot import EditMyCommands, EditMyInfo, GetMyInfo
from maxogram.methods.callback import AnswerOnCallback, Construct
from maxogram.methods.chat import (
    DeleteChat,
    EditChat,
    GetChat,
    GetChatByLink,
    GetChats,
    LeaveChat,
    SendAction,
)
from maxogram.methods.comment import (
    DeleteComment,
    EditComment,
    GetComment,
    GetComments,
    SendComment,
)
from maxogram.methods.member import (
    AddAdmins,
    AddMembers,
    GetAdmins,
    GetMembers,
    GetMembership,
    RemoveAdmin,
    RemoveMember,
)
from maxogram.methods.message import (
    DeleteMessage,
    EditMessage,
    GetMessageById,
    GetMessages,
    SendMessage,
)
from maxogram.methods.pin import GetPinnedMessage, PinMessage, UnpinMessage
from maxogram.methods.subscription import GetSubscriptions, Subscribe, Unsubscribe
from maxogram.methods.update import GetUpdates
from maxogram.methods.upload import GetUploadUrl
from maxogram.methods.video import GetVideoAttachmentDetails

__all__ = [
    # base
    "MaxMethod",
    # bot
    "GetMyInfo",
    "EditMyCommands",
    "EditMyInfo",
    # chat
    "GetChats",
    "GetChat",
    "GetChatByLink",
    "EditChat",
    "DeleteChat",
    "SendAction",
    "LeaveChat",
    # pin
    "GetPinnedMessage",
    "PinMessage",
    "UnpinMessage",
    # member
    "GetMembers",
    "AddMembers",
    "RemoveMember",
    "GetMembership",
    "GetAdmins",
    "AddAdmins",
    "RemoveAdmin",
    # message
    "SendMessage",
    "EditMessage",
    "DeleteMessage",
    "GetMessages",
    "GetMessageById",
    # comment
    "GetComments",
    "SendComment",
    "EditComment",
    "DeleteComment",
    "GetComment",
    # callback
    "AnswerOnCallback",
    "Construct",
    # subscription
    "GetSubscriptions",
    "Subscribe",
    "Unsubscribe",
    # upload
    "GetUploadUrl",
    # video
    "GetVideoAttachmentDetails",
    # update
    "GetUpdates",
]
