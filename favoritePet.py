import googleapiclient.discovery
import psycopg2     
from googleapiclient.errors import HttpError

# these are the lists for dog videos
videoIds = []        
videoTitles = []     
duration = []
viewCount = []
likeCount = []
favoriteCount = []
commentCount = []

# these are the lists for cat videos
catVideoIds = []
catVideoTitles = []
catVideoDuration = []
catVideoViewCount = []
catVideoLikeCount = []
catVideoFavoriteCount = []
catVideoCommentCount = []

apiServiceName = 'youtube'
apiVersion = 'v3'
apiKey = ''

youtube = googleapiclient.discovery.build(apiServiceName, apiVersion, developerKey=apiKey)

# Get top 10 dog videos in Sweden followed by the stats of each (duration, viewCount, likeCount, favoriteCount, commentCount)
# and store them in lists
try:
    requestDogVideos = youtube.search().list(part="id, snippet", type="video", regionCode = "SE", q="dog videos", order="relevance", maxResults=10, fields="items(id(videoId), snippet(title))")
    responseForDogVideos = requestDogVideos.execute()
    for item in responseForDogVideos.get('items', []):
        try:
            videoId = item['id']['videoId']
            videoIds.append(videoId)
            videoTitles.append(item['snippet']['title'])
            statsOfADogVideo = youtube.videos().list(part="statistics, contentDetails", id=videoId, fields="items(statistics, contentDetails(duration))").execute()
            videoData = statsOfADogVideo['items'][0]
            duration.append(videoData['contentDetails']['duration'])
            viewCount.append(int(videoData['statistics'].get('viewCount', 0)))                                          
            likeCount.append(int(videoData['statistics'].get('likeCount', 0)))
            favoriteCount.append(int(videoData['statistics'].get('favoriteCount', 0)))
            commentCount.append(int(videoData['statistics'].get('commentCount', 0)))
        except (KeyError, IndexError, TypeError, ValueError) as e:
            print(f"Data Error- skipping video {item.get('id', {}).get('videoId', 'unknown')}: {e}")
        except HttpError as e:
            print(f"YouTube API Error {e}")
        except Exception as e:      # A catch-all for anything unexpected that wasn’t caught above.
            print(f"Unexpected Error {e}")
except HttpError as e:
    print(f"[API Request Error] Failed to search for videos {e}")
except Exception as e:
    print(f"[Unexpected Error] Initial search failed {e}")

# Get top 10 cat videos in Sweden followed by the stats of each (duration, viewCount, likeCount, favoriteCount, commentCount)
# and store them in lists
try:
    requestCatVideos = youtube.search().list(part='id, snippet', regionCode='SE', type='video', q='cat videos', order='relevance', maxResults=10, fields='items(id(videoId), snippet(title))').execute()
    for item in requestCatVideos.get('items', []): 
        try:
            videoId = item['id']['videoId']   
            catVideoIds.append(videoId)
            catVideoTitles.append(item['snippet']['title'])          
            requestStats = youtube.videos().list(part='statistics, contentDetails', id = videoId, fields="items(contentDetails(duration), statistics(viewCount, likeCount, favoriteCount, commentCount))").execute()
            videoData = requestStats['items'][0]
            catVideoDuration.append(videoData['contentDetails']['duration'])
            catVideoViewCount.append(int(videoData['statistics'].get('viewCount', 0)))
            catVideoLikeCount.append(int(videoData['statistics'].get('likeCount', 0)))
            catVideoFavoriteCount.append(int(videoData['statistics'].get('favoriteCount', 0)))
            catVideoCommentCount.append(int(videoData['statistics'].get('commentCount', 0)))
        except (KeyError, IndexError, TypeError, ValueError) as e:
            print(f"[Data Error] Skipping Video {item.get('id', {}).get('videoId', 'unknown')}: {e}")
        except HttpError as e:
            print(f"[YouTube API Error] {e}")
        except Exception as e:
            print(f"[Unexpected Error] {e}")
except HttpError as e:
    print(f"[API Request Error] Failed to search for videos {e}")
except Exception as e:
    print(f"[Unexpected Error] Initial search failed {e}")

# Use these lists to create a list of tuples and store them into the postgres database
# query the database to fetch the most watched video 
loadDogDataIntoTheDatabase = list(zip(videoIds, videoTitles, duration, viewCount, likeCount, favoriteCount, commentCount))
loadCatDataIntoTheDatabase = list(zip(catVideoIds, catVideoTitles, catVideoDuration, catVideoViewCount, catVideoLikeCount, catVideoFavoriteCount, catVideoCommentCount))
insertQueryForDogData = ''' INSERT INTO "youtubeETL"."dog_videos" ("videoIds", "videoTitles", "duration", "viewCount", "likeCount", "favoriteCount", "commentCount")
 VALUES (%s, %s, %s, %s, %s, %s, %s)
'''
insertQueryForCatData = ''' INSERT INTO "youtubeETL"."cat_videos" ("videoIds", "videoTitles", "duration", "viewCount", "likeCount", "favoriteCount", "commentCount")
VALUES (%s, %s, %s, %s, %s, %s, %s)
'''

getMaxViewCountForCatVideo = ''' select Max("viewCount") from "youtubeETL".cat_videos '''
getMaxViewCountForDogVideo = ''' select Max("viewCount") from "youtubeETL".dog_videos '''

# This creates a connection to your database.
conn = psycopg2.connect(
    dbname = 'postgres',
    user = '',
    password = '',
    host = 'localhost',
    port = ''
)

# This creates a cursor object, which allows you to execute SQL queries in Python.
cursor = conn.cursor()
cursor.executemany(insertQueryForDogData, loadDogDataIntoTheDatabase)
cursor.executemany(insertQueryForCatData, loadCatDataIntoTheDatabase)
cursor.execute(getMaxViewCountForDogVideo)
dogVideoMaxViewCount = cursor.fetchone()[0]
cursor.execute(getMaxViewCountForCatVideo)
catVideoMaxViewCount = cursor.fetchone()[0]
conn.commit()
cursor.close()
conn.close()

print('dog video max view count: ',dogVideoMaxViewCount)
print('cat video max view count: ',catVideoMaxViewCount)

if dogVideoMaxViewCount > catVideoMaxViewCount:
    print('Dog is the most favorite pet in Sweden.')
else:
    print('Cat is the most favorite pet in Sweden.')
