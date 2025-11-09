# Disclosure Summary

In total, our dataset contains 43 vulnerable RPKI Publication Points (PPs).  
To obtain contact information for the PP operators, we employed four approaches:

1. Searching the official websites of the PPs via search engines.  
2. Querying PEERINGDB for operator contact emails.  
3. Examining the ROAs stored at each PP to determine which ASes are authorized to originate the prefixes, thereby inferring the likely operator of the PP.  
4. Performing WHOIS queries on the relevant domains to locate email addresses.

Using these methods, we successfully identified contact emails for 37 PPs.  
A total of 35 notifications were sent, noting that two operators manage two PPs each.

Responses were received from 8 operators. From these replies, we observed the following:

- 3 operators indicated that their PPs were deployed primarily for testing or research purposes.  
  As a result, these PPs did not fully implement security mechanisms, such as DNSSEC or ROA protection, since the deployments were not intended to host large-scale ROA data.
- 3 operators admitted that they had not deployed DNSSEC at the time of notification.  
  One operator specifically noted that deploying DNSSEC would be operationally complex. After evaluating the trade-offs, they concluded that the potential impact of attacks was smaller than the costs and effort required to implement DNSSEC, and therefore chose not to deploy it.
- 2 operators simply acknowledged the notification and expressed thanks.  

