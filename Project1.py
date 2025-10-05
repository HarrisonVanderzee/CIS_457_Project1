from dnslib import DNSRecord, QTYPE
from socket import socket, SOCK_DGRAM, AF_INET


ROOT_SERVERS = "198.41.0.4", "170.247.170.2", "192.33.4.12", "199.7.91.13", "192.203.230.10", "192.5.5.241", "192.112.36.4", "198.97.190.53",
"192.36.148.17", "192.58.128.30", "193.0.14.129", "199.7.83.42", "202.12.27.33"
DNS_PORT = 53
Domain_Name = ""
Alias = False
cache = {}

# Function to send DNS query and receive response
def send_dns_query(query, server_ip, port=DNS_PORT):
    client_socket = socket(AF_INET, SOCK_DGRAM)
    client_socket.settimeout(5)
    client_socket.sendto(query.pack(), (server_ip, port))

    data, _ = client_socket.recvfrom(512)
    return DNSRecord.parse(data)

# Function to obtain IP addresses from DNS server
def abtain_IPs(domain_parts, servers):
     # Query the root server for records of the TLD
    query = DNSRecord.question(domain_parts, qtype="A")
    query.header.rd = 0
    response = send_dns_query(query, servers, DNS_PORT)

    if domain_name_exists(response, query) == False:
        global exist
        exist = False
        
    

    ipAddr = []
    for ar in response.ar:
        ipAddr.append(str(ar.rdata))

    for rr in response.rr:
        if rr.rtype == QTYPE.CNAME:
            global Alias
            Alias = True
        ipAddr.append(str(rr.rdata))

    return ipAddr

def domain_name_exists(response, query):
    if response.header.rcode == 3:
        print(f"The domain {query.q.qname.idna()} does not exist.")
        return False
    else:
        return True

# Function to loop through servers and attempt to resolve the domain
def loop_through_servers(domain, servers, which_server):
    for i in servers:
        try: 
            server = abtain_IPs(domain, i)
            if exist == False:
                break
            else: 
                if which_server == "TLD":
                    TLD_Servers_Visited.append(i)
                    add_to_cache(domain, i)
                elif which_server == "Auth":
                    Authoritative_Servers_Visited.append(i)
                    if Domain_changed:
                        add_to_cache(OG_Domain, i)
                        return i
                    else:
                        add_to_cache(domain, i)
                        return i
                    
                else:
                    add_to_cache(domain, servers)

                return server
        except Exception as e:
            print(f"Failed to resolve {Domain_Name} using server {i}")
            print(" ")
            if which_server == "TLD":
                TLD_Servers_Visited.append(i)
            else:
                Authoritative_Servers_Visited.append(i)
            continue

# Function to get new domain name if no IP address is found
def new_domain_name(domain_parts, servers):
    query = DNSRecord.question(domain_parts, qtype="A")
    query.header.rd = 0
    response = send_dns_query(query, servers, DNS_PORT)

    for br in response.auth:
        if br.rtype == QTYPE.NS:
            return str(br.rdata)
    return None

def final_output_info(FServer, TServers, AServers, Domain_Name):
    print("--------------------------------------------------")
    print(f"{Print_Domain}'s IP address is {FServer}")
    print(f"TLD Servers Visited: {TServers}")
    print(f"Authoritative Servers Visited: {AServers}")
    if Domain_Name != "":
        print(f"{Domain_Name} cache used:")
    else:
        print("No cache used")
    if Alias:
        print(f"{Print_Domain} is an alias.")
    else:
        print(f"{Print_Domain} is not an alias.")
    print("--------------------------------------------------")

def add_to_cache(domain, ip):
    cache[domain] = ip

def check_cache(domain):
    if domain in cache:
        return cache[domain]
    return None

def remove_from_cache(domain):
    if domain in cache:
        del cache[domain]
    else:
        print(f"{domain} not found in cache.")

def list_cache():
    return cache

def clear_cache():
    cache.clear()

# Main loop
Program_Run_Count = 0
while True:
    exist = True
    Domain_changed = False
    OG_Domain = ""
    Beginning_Loop = True
    TLD_Servers_Visited = []
    Authoritative_Servers_Visited = []
    FinalServers = []
    # Get user input
    if Program_Run_Count == 0:
        print("--------------------------------------------------")
        print("Enter a domain name to resolve")
        print("Enter .list to list the cache")
        print("Enter .clear to clear the cache")
        print("Enter .remove Domain Name to remove that Domain from the cache")
        print("Enter .exit to exit the program")
        print("--------------------------------------------------")
        print(" ")

    while Beginning_Loop:
        Domain_Name = input("Domain Name: ")
        if Domain_Name == ".list":
            print(list_cache())
        elif Domain_Name == ".clear":
            clear_cache()
            print("Cache cleared.")
        elif Domain_Name.startswith(".remove"):
            domain_to_remove = Domain_Name.split(" ")[1]
            remove_from_cache(domain_to_remove)
            print(f"Removed {domain_to_remove} from cache.")
        elif Domain_Name == '':
            print("Please enter a valid domain name.")
        else:
            Beginning_Loop = False

    if Domain_Name == '.exit':
        break
            
    Print_Domain = Domain_Name
    while FinalServers == []:
        # Split the domain name into parts
        domain_parts = Domain_Name.split('.')
        if domain_parts[len(domain_parts) - 1] == '':
            domain_parts = domain_parts[:-1]
        len1 = len(domain_parts) - 1
        len2 = len(domain_parts) - 2

        Program_Run_Count += 1
        try:
            # Check the cache for the full domain name
            if check_cache(Domain_Name):
                cached_ip = check_cache(Domain_Name)
                print(f"Cache hit! The IP address for {Domain_Name} is {cached_ip}")
                FinalServers = cached_ip
                final_output_info(FinalServers, TLD_Servers_Visited, Authoritative_Servers_Visited, Domain_Name)

            # Check the cache for the domain without subdomains
            elif  check_cache(domain_parts[len2] + '.' + domain_parts[len1]):
                cached_ip = check_cache(domain_parts[len2] + '.' + domain_parts[len1])
                print(f"Cache hit! The IP address for {domain_parts[len2] + '.' + domain_parts[len1]} is {cached_ip}")
                AuthServers = cached_ip

                # Checkes if the Authoritative Server returned an IP address or another domain name
                if AuthServers != []:
                    print("--------------------------------------------------")
                    print("Abtaining IPs from Authoritative Server")
                    FinalServers = loop_through_servers(Domain_Name, AuthServers, "Auth")
                    final_output_info(FinalServers, TLD_Servers_Visited, Authoritative_Servers_Visited, domain_parts[len2] + '.' + domain_parts[len1])
                else:
                    # If another domain name is returned, it sets the Domain_Name to that and starts the process over
                    if exist == False:
                        print("Domain does not exist.")
                        break
                    Domain_Name = new_domain_name(domain_parts[len2] + '.' + domain_parts[len1], TLDServers[0])
                    print(f"New Domain Name: {Domain_Name}")

            # Check the cache for the TLD
            elif check_cache(domain_parts[len1]):
                cached_ip = check_cache(domain_parts[len1])
                print(f"Cache hit! The IP address for {domain_parts[len1]} is {cached_ip}")
                cache_ip = list(cached_ip)
                print(cache_ip)
                TLDServers = cached_ip

                 # Abtaining Authoritative Servers from TLD Server
                print("--------------------------------------------------")
                print("Abtaining Authoritative Servers from TLD Server")
                AuthServers = loop_through_servers(domain_parts[len2] + '.' + domain_parts[len1], TLDServers, "TLD")
                print(AuthServers)

                # Checkes if the Authoritative Server returned an IP address or another domain name
                if AuthServers != []:
                    print("--------------------------------------------------")
                    print("Abtaining IPs from Authoritative Server")
                    FinalServers = loop_through_servers(Domain_Name, AuthServers, "Auth")
                    final_output_info(FinalServers, TLD_Servers_Visited, Authoritative_Servers_Visited, domain_parts[len1])
                else:
                    # If another domain name is returned, it sets the Domain_Name to that and starts the process over
                    if exist == False:
                        print("Domain does not exist.")
                        break
                    Domain_Name = new_domain_name(domain_parts[len2] + '.' + domain_parts[len1], TLDServers[0])
                    print(f"New Domain Name: {Domain_Name}")
            
            # If no cache hit, proceed with normal DNS resolution
            else:
                print("Cache miss! Proceeding with DNS resolution.")
                # Abtaining TLD Servers from Root Server
                print("--------------------------------------------------")
                print("Abtaining TLD Servers from Root Server")
                TLDServers = loop_through_servers(domain_parts[len1], ROOT_SERVERS, "Root")
                if exist == False:
                    break
                print(TLDServers)
                    

                # Abtaining Authoritative Servers from TLD Server
                print("--------------------------------------------------")
                print("Abtaining Authoritative Servers from TLD Server")
                AuthServers = loop_through_servers(domain_parts[len2] + '.' + domain_parts[len1], TLDServers, "TLD")
                print(AuthServers)

                # Checkes if the Authoritative Server returned an IP address or another domain name
                if AuthServers != [] and AuthServers != None:
                    print("--------------------------------------------------")
                    print("Abtaining IPs from Authoritative Server")
                    FinalServers = loop_through_servers(Domain_Name, AuthServers, "Auth")
                    final_output_info(FinalServers, TLD_Servers_Visited, Authoritative_Servers_Visited, "")
                    OG_Domain = ""
                else:
                    # If another domain name is returned, it sets the Domain_Name to that and starts the process over
                    if exist == False:
                        print("Domain does not exist.")
                        break
                    if OG_Domain == "":
                        OG_Domain = Domain_Name
                    Domain_changed = True
                    Domain_Name = new_domain_name(domain_parts[len2] + '.' + domain_parts[len1], TLDServers[0])
                    print(f"New Domain Name: {Domain_Name}")
        except Exception as e:
            print("Failed to resolve the domain. Please try again.")
            print(e)
        
