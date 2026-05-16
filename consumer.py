import pika
import json
import os
import time
from datetime import datetime

def save_log_to_file(data):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_message = f"[{timestamp}] ACTION: {data.get('action')} | STATUS: {data.get('status')} | DETAILS: {json.dumps(data)}\n"
    
    with open("system_logs.log", "a", encoding="utf-8") as f:
        f.write(log_message)

def callback(ch, method, properties, body):
    try:
        data = json.loads(body)
        print(f"[*] Yeni Log Isleniyor: {data}")
        
        save_log_to_file(data)
        
        if properties.reply_to and properties.correlation_id:
            response = {"status": "success", "info": "RabbitMQ Consumer: Log dosyaya basariyla yazildi!"}
            ch.basic_publish(
                exchange='',
                routing_key=properties.reply_to,
                properties=pika.BasicProperties(
                    correlation_id=properties.correlation_id
                ),
                body=json.dumps(response)
            )
        
        ch.basic_ack(delivery_tag=method.delivery_tag)
    except Exception as e:
        print(f"[!] Log isleme hatasi: {e}")

def main():
    connection = None
    while True:
        try:
            connection = pika.BlockingConnection(pika.ConnectionParameters(host='proje_rabbitmq'))
            print("RabbitMQ baglantisi basarili!")
            break
        except pika.exceptions.AMQPConnectionError:
            print("RabbitMQ henuz hazir degil, 5 saniye bekleniyor...")
            time.sleep(5)

    channel = connection.channel()

    channel.queue_declare(queue='yeni_log_kuyrugu', durable=True)
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='yeni_log_kuyrugu', on_message_callback=callback)

    print(' [*] RabbitMQ RPC Log Yoneticisi Baslatildi.')
    channel.start_consuming()

if __name__ == '__main__':
    main()