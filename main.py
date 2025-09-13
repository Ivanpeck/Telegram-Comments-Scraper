import asyncio
from pyrogram import Client
from pyrogram.errors import ChannelPrivate, UsernameInvalid, MsgIdInvalid, FloodWait
import datetime
import pandas as pd
API_ID = 'My API_ID'# заменить на свой API_ID
API_HASH = 'My API_HASH'# заменить на свой API_HASH

CHANNELS = ["vikaflowers1977",'auto_manya','baraholka_yeysk','novosti1','tambov_smi']  # или числовой id без t.me/. Тут нужно вставить интересующие вас паблики

async def has_comments(app: Client, chat_id, post_id: int) -> bool:
    try:
        async for _ in app.get_discussion_replies(chat_id, post_id, limit=1):
            return True
        return False
    except MsgIdInvalid:
        # У поста нет треда обсуждения или ID неподходит для этого метода
        return False
    except ChannelPrivate:
        # Связанный чат приватный и у вас нет доступа
        return False
    #Перенес в main
    #except FloodWait as e:
    #        print(f"ОСТАНОВКА на {e.value} сек")
    #        await asyncio.sleep(e.value)  # подождать столько, сколько требует Telegram
    #        return await has_comments(app, chat_id, post_id)


def format_author(msg) -> str:
    u = msg.from_user
    if u:
        return u.username or u.first_name or "Anonymous"
    if msg.sender_chat:
        return msg.sender_chat.title or "Anonymous"
    return "Anonymous"

def format_text(msg) -> str:
    return msg.text or msg.caption or "<медиа>"

async def main():
    data = []
    data_count = 0
    async with Client("session", api_id=API_ID, api_hash=API_HASH) as app:
        for CHANNEL in CHANNELS:
            try:
                async for post in app.get_chat_history(CHANNEL, limit=300):
                    if not getattr(post, "id", None):
                        continue
                
                    # Пропускаем посты без комментариев или без доступа к треду
                    try:
                        flag_has_comments = await has_comments(app, CHANNEL, post.id)
                    except FloodWait as e:
                        print(f"ОСТАНОВКА на {e.value} сек")
                        data.append({
                            'CHANNEL':CHANNEL,
                            'post_id':None,
                            'post_text':e.value,
                            'comment_id':None,'comment_text':None,'comment_author':None,
                            'type':'wait',
                            'collection_time':datetime.datetime.now().time().strftime("%H:%M:%S")
                            })
                        await asyncio.sleep(e.value)  # подождать столько, сколько требует Telegram
                        flag_has_comments = await has_comments(app, CHANNEL, post.id)
                    if not flag_has_comments:
                        continue
                
                    await asyncio.sleep(1)  # лёгкий троттлинг

                    print(f"Пост #{post.id}: {format_text(post)}")
                    data.append({
                            'CHANNEL':CHANNEL,
                            'post_id':post.id,
                            'post_text':format_text(post),
                            'comment_id':None,
                            'comment_text':None,
                            'comment_author':None,
                            'type':'post',
                            'collection_time':datetime.datetime.now().time().strftime("%H:%M:%S")
                            })
                
                    # Тянем комментарии; тоже страхуемся
                    try:
                        async for comment in app.get_discussion_replies(CHANNEL, post.id):
                            author = format_author(comment)
                            text = format_text(comment)
                            print(f"  └─ [{author}] {text}")
                            data.append({
                            'CHANNEL':CHANNEL,
                            'post_id':post.id,
                            'post_text':format_text(post),
                            'comment_id':comment.id,
                            'comment_text':text,
                            'comment_author':author,
                            'type':'comment',
                            'collection_time':datetime.datetime.now().time().strftime("%H:%M:%S")
                            })
                        if data_count%10==0:
                            pd.DataFrame(data).to_excel('Комментарии.xlsx',index=False)
                        data_count+=1
                    except MsgIdInvalid:
                        # На всякий случай — если тред внезапно недоступен
                        pass
                    except ChannelPrivate:
                        print("  └─ [нет доступа к обсуждению (приватный чат)]")
                    except FloodWait as e:
                        print(f"ОСТАНОВКА на {e.value} сек")                    
                        data.append({
                            'CHANNEL':CHANNEL,
                            'post_id':None,
                            'post_text':e.value,
                            'comment_id':None,
                            'comment_text':None,
                            'comment_author':None,
                            'type':'wait',
                            'collection_time':datetime.datetime.now().time().strftime("%H:%M:%S")
                            })
                        await asyncio.sleep(e.value)  # подождать столько, сколько требует Telegram

            except UsernameInvalid:
                print("Ошибка: некорректное имя пользователя канала. Укажите @username без 't.me/'.")
            except ChannelPrivate:
                print("Ошибка: канал/связанный чат приватный или у вас нет доступа.")



if __name__ == "__main__":
    asyncio.run(main())