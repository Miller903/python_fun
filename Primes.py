import requests
url='https://en.wikipedia.org/wiki/List_of_prime_numbers'
request=requests.get(url)
data=request.text
#print(data)
primes=[]
j=1
for x in range(0,len(data)):
    if(data[x:x+9]=="</a></td>"):
        while(data[x-j].isalnum()):
            j+=1
        primes.append(int(data[x-j+1:x]))
        j=1
    elif(data[x:x+10]=="</td></tr>"):
        if(data[x-6].isalnum()):
            j=6
            while(data[x-j].isalnum()):
                j+=1
            primes.append(int(data[x-j+1:x-5]))
            j=1
print(primes)
    

